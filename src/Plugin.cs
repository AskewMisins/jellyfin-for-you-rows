// For You Rows: recommendation rows on Jellyfin's home screen.
// Everything is worked out on your own server from what each person watched. Nothing is sent anywhere.
using MediaBrowser.Common.Configuration;
using MediaBrowser.Common.Plugins;
using MediaBrowser.Controller;
using MediaBrowser.Controller.Plugins;
using MediaBrowser.Model.Plugins;
using MediaBrowser.Model.Serialization;
using Microsoft.Extensions.DependencyInjection;

namespace Jellyfin.Plugin.ForYouRows;

public class PluginConfiguration : BasePluginConfiguration
{
}

public class Plugin(IApplicationPaths paths, IXmlSerializer serializer)
    : BasePlugin<PluginConfiguration>(paths, serializer)
{
    public override Guid Id => Guid.Parse("d9b14fe2-6fab-4f03-ae56-91a9a27870e9");

    public override string Name => "For You Rows";

    public override string Description => "Recommendation rows from what each person watched. Nothing leaves your server.";
}

public class ServiceRegistrator : IPluginServiceRegistrator
{
    public void RegisterServices(IServiceCollection services, IServerApplicationHost host)
    {
        services.AddSingleton<Library>();
        services.AddSingleton<WatchHistory>();
        services.AddSingleton<Recommender>();
    }
}
