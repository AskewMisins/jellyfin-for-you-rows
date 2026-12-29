using Jellyfin.Data.Enums;
using MediaBrowser.Controller.Entities;
using MediaBrowser.Controller.Library;
using MediaBrowser.Model.Entities;

namespace Jellyfin.Plugin.ForYouRows;

/// <summary>A film or show with its "fingerprint": what it's about, who made it, who is in it, each with a weight.</summary>
public sealed class Title
{
    public required BaseItem Item { get; init; }

    public Dictionary<string, double> Fingerprint { get; set; } = [];

    /// <summary>Made for children. Never counts as a grown-up's taste.</summary>
    public bool ForKids { get; init; }

    /// <summary>The film series it belongs to, like all parts of one trilogy.</summary>
    public string? Series { get; init; }
}

/// <summary>Turns everything in the library into fingerprints that can be compared.</summary>
public class Library(ILibraryManager libraryManager)
{
    private const double GenreWeight = 1.0;
    private const double TagWeight = 1.2;
    private const double StudioWeight = 0.4;
    private const double MakerWeight = 1.5;
    private const double ActorWeight = 0.8;
    private const int MaxStudios = 3;
    private const int MaxActors = 8;
    private static readonly TimeSpan KeepFor = TimeSpan.FromHours(3);

    private readonly Lock _lock = new();
    private Dictionary<Guid, Title> _titles = [];
    private DateTime _madeAt;

    public Dictionary<Guid, Title> Titles()
    {
        lock (_lock)
        {
            if (_titles.Count == 0 || DateTime.UtcNow - _madeAt > KeepFor)
            {
                _titles = Read();
                _madeAt = DateTime.UtcNow;
            }

            return _titles;
        }
    }

    /// <summary>How much two fingerprints have in common: 0 is nothing, 1 is the same.</summary>
    public static double Likeness(Dictionary<string, double> a, Dictionary<string, double> b)
    {
        if (a.Count > b.Count)
        {
            (a, b) = (b, a);
        }

        return a.Sum(feature => b.TryGetValue(feature.Key, out var other) ? feature.Value * other : 0);
    }

    /// <summary>Makes the length 1, so a film with many tags doesn't win just because of that.</summary>
    public static void Normalize(Dictionary<string, double> fingerprint)
    {
        var length = Math.Sqrt(fingerprint.Values.Sum(x => x * x));
        if (length <= 0)
        {
            return;
        }

        foreach (var key in fingerprint.Keys.ToList())
        {
            fingerprint[key] /= length;
        }
    }

    private Dictionary<Guid, Title> Read()
    {
        var items = libraryManager.GetItemList(new InternalItemsQuery
        {
            IncludeItemTypes = [BaseItemKind.Movie, BaseItemKind.Series],
            Recursive = true,
            IsVirtualItem = false,
        });
        var titles = new Dictionary<Guid, Title>();
        var usedBy = new Dictionary<string, int>();

        foreach (var item in items)
        {
            var features = Features(item);
            foreach (var key in features.Keys)
            {
                usedBy[key] = usedBy.GetValueOrDefault(key) + 1;
            }

            titles[item.Id] = new Title
            {
                Item = item,
                Fingerprint = features,
                ForKids = IsForKids(item),
                Series = item.GetProviderId(MetadataProvider.TmdbCollection),
            };
        }

        // Something rare in common says more than something common: "heist" says more than "Drama".
        // What only one title has can't connect it to anything, so it goes.
        foreach (var title in titles.Values)
        {
            title.Fingerprint = title.Fingerprint
                .Where(f => usedBy[f.Key] > 1)
                .ToDictionary(f => f.Key, f => f.Value * Math.Log(((double)titles.Count / usedBy[f.Key]) + 1));
            Normalize(title.Fingerprint);
        }

        return titles;
    }

    private Dictionary<string, double> Features(BaseItem item)
    {
        var features = new Dictionary<string, double>();
        foreach (var genre in item.Genres)
        {
            features["genre:" + genre] = GenreWeight;
        }

        foreach (var tag in item.Tags)
        {
            features["tag:" + tag.ToLowerInvariant()] = TagWeight;
        }

        foreach (var studio in item.Studios.Take(MaxStudios))
        {
            features["studio:" + studio] = StudioWeight;
        }

        var actors = 0;
        foreach (var person in libraryManager.GetPeople(item))
        {
            if (person.Type is PersonKind.Director or PersonKind.Creator)
            {
                features["person:" + person.Name] = MakerWeight;
            }
            else if (person.Type == PersonKind.Actor && actors++ < MaxActors)
            {
                features.TryAdd("person:" + person.Name, ActorWeight);
            }
        }

        return features;
    }

    private static bool IsForKids(BaseItem item)
    {
        var rating = (item.OfficialRating ?? string.Empty).ToUpperInvariant();
        if (rating is "G" or "TV-G" or "TV-Y" or "TV-Y7" or "TV-Y7-FV")
        {
            return true;
        }

        return rating is "PG" or "TV-PG" or "" && item.Genres.Any(genre => genre is "Family" or "Kids" or "Children");
    }
}
