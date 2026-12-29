using System.Collections.Concurrent;
using Jellyfin.Data.Enums;
using Jellyfin.Database.Implementations.Entities;
using MediaBrowser.Controller.Entities;
using MediaBrowser.Controller.Entities.TV;
using MediaBrowser.Controller.Library;
using MediaBrowser.Model.Entities;

namespace Jellyfin.Plugin.ForYouRows;

public record Card(string Id, string Name, int? Year, string Type);

public record Row(string Key, string Title, List<Card> Items);

/// <summary>Decides which rows a person gets, and what is in them.</summary>
public class Recommender(Library library, WatchHistory history, ILibraryManager libraryManager, IUserManager userManager)
{
    private const int EnoughWatched = 3;
    private const int MaxBecauseRows = 2;
    private static readonly TimeSpan KeepFor = TimeSpan.FromMinutes(15);

    private readonly ConcurrentDictionary<Guid, (DateTime MadeAt, List<Row> Rows)> _cache = new();

    public List<Row> RowsFor(Guid userId)
    {
        if (_cache.TryGetValue(userId, out var cached) && DateTime.UtcNow - cached.MadeAt < KeepFor)
        {
            return cached.Rows;
        }

        var user = userManager.GetUserById(userId);
        if (user is null)
        {
            return [];
        }

        var rows = Make(user);
        _cache[userId] = (DateTime.UtcNow, rows);
        return rows;
    }

    private List<Row> Make(User user)
    {
        var titles = library.Titles();
        var watched = history.For(user, titles);

        // What this account may see is decided by Jellyfin itself: libraries, age limit, blocked tags.
        var allowed = libraryManager
            .GetItemList(new InternalItemsQuery(user)
            {
                IncludeItemTypes = [BaseItemKind.Movie, BaseItemKind.Series],
                Recursive = true,
                IsVirtualItem = false,
            })
            .Select(item => item.Id)
            .Where(titles.ContainsKey)
            .ToHashSet();
        var unseen = allowed
            .Select(id => titles[id])
            .Where(title => title.Item.HasImage(ImageType.Primary) && !watched.ContainsKey(title.Item.Id))
            .ToList();

        var hasAgeLimit = user.MaxParentalRatingScore is not null;
        return hasAgeLimit
            ? ChildRows(user, titles, watched, allowed, unseen)
            : AdultRows(watched, unseen);
    }

    private static List<Row> AdultRows(Dictionary<Guid, Watched> watched, List<Title> unseen)
    {
        var rows = new List<Row>();
        var shown = new Shown();
        var own = watched.Values.Where(w => !w.Title.ForKids).ToList();
        var forAdults = unseen.Where(title => !title.ForKids).ToList();

        // In a small library, 20 titles would be nearly everything that's left, and no recommendation.
        var length = Math.Clamp(forAdults.Count / 3, 5, 20);

        if (own.Count(w => w.Weight > 0) >= EnoughWatched)
        {
            Add(rows, "foryou", "For you", Pick(Rank(own, forAdults), length, shown, 0.25), 5);
        }
        else
        {
            var byRating = forAdults.Select(title => (title, (double)(title.Item.CommunityRating ?? 0) / 10));
            Add(rows, "top", "Best rated, not seen yet", Pick(byRating, length, shown, 0.3), 5);
        }

        AddBecauseRows(rows, own, forAdults, ref shown);

        var forKids = watched.Values.Where(w => w.Title.ForKids).ToList();
        if (forKids.Count(w => w.Weight > 0) >= EnoughWatched)
        {
            Add(rows, "family", "Family night", Pick(Rank(forKids, unseen.Where(title => title.ForKids)), 16, shown, 0.25), 5);
        }

        return rows;
    }

    /// <summary>
    /// An account with an age limit. At home, children's films are often watched on a parent's account,
    /// so what everybody watched of those counts too, but only titles this account may see.
    /// </summary>
    private List<Row> ChildRows(User user, Dictionary<Guid, Title> titles, Dictionary<Guid, Watched> watched, HashSet<Guid> allowed, List<Title> unseen)
    {
        var rows = new List<Row>();
        var family = userManager.GetUsers()
            .Where(other => other.Id != user.Id)
            .SelectMany(other => history.For(other, titles).Values)
            .Concat(watched.Values)
            .Where(w => w.Title.ForKids && w.Weight > 0 && allowed.Contains(w.Title.Item.Id))
            .ToList();

        var again = family
            .GroupBy(w => w.Title.Item.Id)
            .OrderByDescending(group => group.Sum(w => w.Weight * Math.Sqrt(w.Plays)))
            .Take(14)
            .Select(group => group.First().Title)
            .ToList();
        Add(rows, "again", "Watch again", again, 3);

        var known = family.Select(w => w.Title.Item.Id).ToHashSet();
        Add(rows, "foryou", "For you", Pick(Rank(family, unseen.Where(title => !known.Contains(title.Item.Id))), 20, new Shown(), 0.25), 4);
        return rows;
    }

    private static void AddBecauseRows(List<Row> rows, List<Watched> own, List<Title> candidates, ref Shown shown)
    {
        var made = 0;
        foreach (var w in own.Where(w => w.Liked && w.Weight > 0.15).OrderByDescending(w => w.LastPlayed).Take(10))
        {
            // of a film series only the part watched last
            var laterPart = w.Title.Series is not null
                && own.Any(other => other != w && other.Title.Series == w.Title.Series && other.LastPlayed > w.LastPlayed);
            if (laterPart)
            {
                continue;
            }

            // Only what really looks like it: at least a third as close as the closest one.
            var alreadyShown = shown;
            var near = candidates
                .Where(title => !alreadyShown.Ids.Contains(title.Item.Id))
                .Select(title => (Title: title, Score: Library.Likeness(w.Title.Fingerprint, title.Fingerprint)))
                .ToList();
            var closeEnough = Math.Max(0.06, near.Select(x => x.Score).DefaultIfEmpty().Max() / 3);
            var attempt = shown.Copy();
            var picked = Pick(near.Where(x => x.Score >= closeEnough), 14, attempt, 0.1);
            if (picked.Count < 5)
            {
                continue;
            }

            shown = attempt;
            Add(rows, "because" + made, "Because you watched " + w.Title.Item.Name, picked, 5);
            if (++made == MaxBecauseRows)
            {
                return;
            }
        }
    }

    /// <summary>Adds up everything somebody watched into one taste, and scores every title by how close it is.</summary>
    private static List<(Title Title, double Score)> Rank(List<Watched> watched, IEnumerable<Title> candidates)
    {
        var taste = new Dictionary<string, double>();
        foreach (var w in watched)
        {
            foreach (var (key, value) in w.Title.Fingerprint)
            {
                taste[key] = taste.GetValueOrDefault(key) + (value * w.Weight);
            }
        }

        Library.Normalize(taste);
        var startedSeries = watched
            .Where(w => w.Weight > 0.2 && w.Title.Series is not null)
            .Select(w => w.Title.Series!)
            .ToHashSet();

        return candidates.Select(title =>
        {
            var score = Library.Likeness(taste, title.Fingerprint);
            score += 0.10 * ((title.Item.CommunityRating ?? 6) - 6) / 4;                          // well rated: a little up
            score += title.Item.ProductionYear >= DateTime.UtcNow.Year - 1 ? 0.03 : 0;             // new: a tiny bit up
            score += title.Series is not null && startedSeries.Contains(title.Series) ? 0.12 : 0;  // the next part
            return (title, score);
        }).ToList();
    }

    /// <summary>
    /// Best first, but not five of the same: every pick lowers what looks like it.
    /// Of a film series only the first part that hasn't been seen.
    /// </summary>
    private static List<Title> Pick(IEnumerable<(Title Title, double Score)> scored, int count, Shown shown, double variety)
    {
        var left = scored.Where(x => !shown.Ids.Contains(x.Title.Item.Id)).OrderByDescending(x => x.Score).Take(120).ToList();
        var picked = new List<Title>();
        while (picked.Count < count && left.Count > 0)
        {
            var best = left.MaxBy(x => x.Score - (variety * picked
                .Select(p => Library.Likeness(p.Fingerprint, x.Title.Fingerprint))
                .DefaultIfEmpty()
                .Max()));
            left.Remove(best);
            var title = best.Title;
            if (title.Series is not null)
            {
                if (!shown.Series.Add(title.Series))
                {
                    continue;
                }

                title = left
                    .Select(x => x.Title)
                    .Where(other => other.Series == title.Series)
                    .Append(title)
                    .MinBy(part => part.Item.PremiereDate ?? DateTime.MaxValue)!;
            }

            picked.Add(title);
            shown.Ids.Add(title.Item.Id);
        }

        return picked;
    }

    private static void Add(List<Row> rows, string key, string name, List<Title> titles, int atLeast)
    {
        if (titles.Count >= atLeast)
        {
            rows.Add(new Row(key, name, titles.Select(ToCard).ToList()));
        }
    }

    private static Card ToCard(Title title) => new(
        title.Item.Id.ToString("N"),
        title.Item.Name,
        title.Item.ProductionYear,
        title.Item is Series ? "Series" : "Movie");

    /// <summary>What is on the page already, so nothing shows up twice.</summary>
    private sealed class Shown
    {
        public HashSet<Guid> Ids { get; private init; } = [];

        public HashSet<string> Series { get; private init; } = [];

        public Shown Copy() => new() { Ids = [.. Ids], Series = [.. Series] };
    }
}
