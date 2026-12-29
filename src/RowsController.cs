using System.Reflection;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace Jellyfin.Plugin.ForYouRows;

[ApiController]
public class RowsController(Recommender recommender) : ControllerBase
{
    [HttpGet("/ForYouRows/rows.js")]
    public ActionResult Script()
    {
        using var reader = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("rows.js")!);
        return Content(reader.ReadToEnd(), "text/javascript");
    }

    /// <summary>The rows of whoever is signed in. There is no way to ask for somebody else's.</summary>
    [HttpGet("/ForYouRows/Rows")]
    [Authorize]
    public ActionResult Rows() =>
        Guid.TryParse(User.FindFirst("Jellyfin-UserId")?.Value, out var userId)
            ? new JsonResult(recommender.RowsFor(userId))
            : Unauthorized();
}
