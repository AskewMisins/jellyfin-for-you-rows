using System.Reflection;
using System.Runtime.Loader;
using System.Text.Json.Serialization;
using MediaBrowser.Model.Tasks;
using Microsoft.Extensions.Logging;
using Newtonsoft.Json.Linq;

namespace Jellyfin.Plugin.ForYouRows;

/// <summary>
/// Adds one line, our script, to Jellyfin's web page. The File Transformation plugin does that in memory,
/// so no file of Jellyfin is changed.
/// </summary>
public class HomePageTask(ILogger<HomePageTask> logger) : IScheduledTask
{
    public string Name => "For You Rows: add the rows to the home screen";

    public string Key => "ForYouRowsStartup";

    public string Description => "Runs by itself when Jellyfin starts.";

    public string Category => "Startup Services";

    public IEnumerable<TaskTriggerInfo> GetDefaultTriggers() =>
        [new TaskTriggerInfo { Type = TaskTriggerInfoType.StartupTrigger }];

    public Task ExecuteAsync(IProgress<double> progress, CancellationToken cancellationToken)
    {
        var fileTransformation = AssemblyLoadContext.All
            .SelectMany(context => context.Assemblies)
            .FirstOrDefault(assembly => assembly.FullName?.Contains(".FileTransformation") ?? false)
            ?.GetType("Jellyfin.Plugin.FileTransformation.PluginInterface");

        if (fileTransformation is null)
        {
            logger.LogWarning("For You Rows: the plugin File Transformation is missing, so there are no rows on the home screen");
            return Task.CompletedTask;
        }

        fileTransformation.GetMethod("RegisterTransformation")?.Invoke(null, [new JObject
        {
            ["id"] = "84833a40-7f02-4f9b-99e4-7af39ce27661",
            ["fileNamePattern"] = "index.html",
            ["callbackAssembly"] = GetType().Assembly.FullName,
            ["callbackClass"] = typeof(HomePage).FullName,
            ["callbackMethod"] = nameof(HomePage.AddScript),
        }]);
        logger.LogInformation("For You Rows: ready");
        return Task.CompletedTask;
    }
}

public class PagePayload
{
    [JsonPropertyName("contents")]
    public string? Contents { get; set; }
}

public static class HomePage
{
    // changes with every build, so browsers don't keep an old script
    private static readonly string Build = Assembly.GetExecutingAssembly().ManifestModule.ModuleVersionId.ToString("N")[..8];

    public static string AddScript(PagePayload page) => (page.Contents ?? string.Empty)
        .Replace("</head>", $"<script defer src=\"../ForYouRows/rows.js?v={Build}\"></script></head>");
}
