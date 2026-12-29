using Jellyfin.Data.Enums;
using Jellyfin.Database.Implementations.Entities;
using MediaBrowser.Controller.Entities;
using MediaBrowser.Controller.Entities.TV;
using MediaBrowser.Controller.Library;

namespace Jellyfin.Plugin.ForYouRows;

/// <summary>One title somebody watched, and how much it says about their taste.</summary>
/// <param name="Title">What was watched.</param>
/// <param name="Weight">Above 0: they like this kind. Below 0: they stopped early and never came back.</param>
/// <param name="LastPlayed">When it was watched last.</param>
/// <param name="Plays">How many times, or how many episodes.</param>
/// <param name="Liked">Finished or a favourite, so good enough for "Because you watched".</param>
public sealed record Watched(Title Title, double Weight, DateTime LastPlayed, int Plays, bool Liked);

/// <summary>Reads what a person watched from Jellyfin and gives every title a weight.</summary>
public class WatchHistory(ILibraryManager libraryManager, IUserDataManager userData)
{
    /// <summary>After this many days something counts half as much, after twice that a quarter.</summary>
    private const double HalfLifeDays = 150;

    private const int UnknownDateDaysAgo = 200;
    private const int GaveUpAfterDays = 14;

    public Dictionary<Guid, Watched> For(User user, Dictionary<Guid, Title> titles)
    {
        var watched = new Dictionary<Guid, Watched>();
        AddFilms(user, titles, watched);
        AddShows(user, titles, watched);
        return watched;
    }

    private static double Fading(DateTime lastPlayed) =>
        Math.Pow(0.5, Math.Max(0, (DateTime.UtcNow - lastPlayed).TotalDays) / HalfLifeDays);

    private void AddFilms(User user, Dictionary<Guid, Title> titles, Dictionary<Guid, Watched> watched)
    {
        foreach (var title in titles.Values.Where(t => t.Item is not Series))
        {
            var data = userData.GetUserData(user, title.Item);
            if (data is null || (!data.Played && data.PlaybackPositionTicks <= 0 && !data.IsFavorite))
            {
                continue;
            }

            var lastPlayed = data.LastPlayedDate ?? DateTime.UtcNow.AddDays(-UnknownDateDaysAgo);
            var part = title.Item.RunTimeTicks > 0 ? (double)data.PlaybackPositionTicks / title.Item.RunTimeTicks.Value : 0;
            var gaveUp = part < 0.25 && (DateTime.UtcNow - lastPlayed).TotalDays > GaveUpAfterDays;
            var weight = data.Played ? 1 : gaveUp ? -0.25 : 0.4 + (part * 0.5);
            if (data.IsFavorite)
            {
                weight = Math.Max(weight, 0.8) * 1.5;
            }

            if (weight > 0)
            {
                weight *= Fading(lastPlayed);
            }

            watched[title.Item.Id] = new Watched(title, weight, lastPlayed, Math.Max(1, data.PlayCount), data.Played || data.IsFavorite);
        }
    }

    private void AddShows(User user, Dictionary<Guid, Title> titles, Dictionary<Guid, Watched> watched)
    {
        InternalItemsQuery Episodes() => new(user) { IncludeItemTypes = [BaseItemKind.Episode], Recursive = true };
        var finished = Episodes();
        finished.IsPlayed = true;
        var started = Episodes();
        started.IsResumable = true;

        var shows = libraryManager.GetItemList(finished)
            .Concat(libraryManager.GetItemList(started))
            .OfType<Episode>()
            .DistinctBy(episode => episode.Id)
            .GroupBy(episode => episode.SeriesId);

        foreach (var show in shows)
        {
            if (!titles.TryGetValue(show.Key, out var title))
            {
                continue;
            }

            var episodes = show.Select(episode => userData.GetUserData(user, episode)).Where(data => data is not null).ToList();
            var lastPlayed = episodes.Max(data => data!.LastPlayedDate) ?? DateTime.UtcNow.AddDays(-UnknownDateDaysAgo);
            var done = episodes.Count(data => data!.Played);

            // One episode somebody only started says very little. Every finished one says a bit more, up to a limit.
            var weight = done == 0 ? 0.1 : Math.Min(2, 0.4 + (0.3 * Math.Log2(1 + done)));
            watched[show.Key] = new Watched(title, weight * Fading(lastPlayed), lastPlayed, Math.Max(1, episodes.Count), done >= 2);
        }
    }
}
