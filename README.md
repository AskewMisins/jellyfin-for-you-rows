# For You Rows for Jellyfin

**Your own Jellyfin suggests what to watch next, based on what you watched before. No AI, no account, and nothing leaves your server.**

![Keep it at home. Home network or VPN only. Never open to the internet. Use it at your own risk, there is no guarantee.](docs/safety.svg)

![Jellyfin's home screen with three extra rows: For you, Because you watched Silver Tongue, and Family night](docs/guide/hero.jpg)

[What you get](#what-you-get) · [Install it](#install-it) · [How it decides](#how-it-decides) · [Take it off again](#take-it-off-again) · [What isn't tested](#what-isnt-tested)

> [!WARNING]
> **Keep your Jellyfin at home.** Use it on your home network, or from outside through a VPN like Tailscale or WireGuard. If you open it to the internet anyway, that's at your own risk, and nobody can promise that it's safe.

## Why I made it

The big streaming services always have a row that says "For you". My own server had hundreds of films and shows, and only showed me what was added last. So I stood there scrolling, and ended up watching something I'd already seen.

I wanted that row at home. But without sending what my family watches to anybody.

## What you get

New rows on the home screen, under **Next Up**. Everybody gets their own.

| Row | What is in it |
|---|---|
| **For you** | Films and shows you haven't seen, closest to what you like |
| **Because you watched …** | Titles that look like something you finished lately. Two of these rows at most |
| **Family night** | Children's films, picked from the ones you've watched together. They never count as *your* taste |
| **Best rated, not seen yet** | For somebody new, until three titles have been watched |

**An account with an age limit** gets two rows instead: **Watch again** and **For you**, both with children's titles only.

## Install it

You need **Jellyfin 12.4** and an account that is an administrator. It takes about five minutes.

### 1. Open the plugin settings

Click your picture at the top right, then **Dashboard**, and **Plugins** on the left.

![The Plugins page. The button Manage Repositories has a red outline](docs/guide/1-plugins.jpg)

Click **Manage Repositories** (1). A repository is just an address where Jellyfin looks for plugins.

### 2. Add two addresses

Click **New Repository**, and fill it in like this:

![The window New Repository with three numbered outlines](docs/guide/2-address.jpg)

1. A name. You can choose it yourself.
2. The address.
3. **Add.**

Do that twice, once for each of these:

| Name | Address |
|---|---|
| File Transformation | `https://www.iamparadox.dev/jellyfin/plugins/manifest.json` |
| For You Rows | `https://raw.githubusercontent.com/AskewMisins/jellyfin-for-you-rows/main/manifest.json` |

**File Transformation** isn't made by me. It lets plugins add something to Jellyfin's web page without changing its files, and this plugin needs it.

### 3. Install both

Go back to **Plugins**.

![The list of plugins with three numbered outlines](docs/guide/3-find.jpg)

1. Choose **Available**.
2. Type the name.
3. Click the plugin.

![The page of the plugin. The button Install has a red outline](docs/guide/4-install.jpg)

Click **Install**. Jellyfin warns you that plugins from others can be risky. That's true for every plugin, and a good reason to only take ones you trust. All the code of this one is on this page.

Do this for **File Transformation** and for **For You Rows**.

### 4. Restart Jellyfin

![The dashboard. The button Restart has a red outline](docs/guide/5-restart.jpg)

Go to **Dashboard** and click **Restart**. Anybody who is watching right now gets cut off, so ask first.

### 5. Look at the home screen

Wait a minute and open Jellyfin again. The new rows are under **Next Up**. If you don't see them, press Ctrl + F5 once.

## How it decides

It's a small calculation, not AI. You can read all of it in [`src/Recommender.cs`](src/Recommender.cs).

1. **Every title gets a fingerprint.** Its genres, tags, studio, who made it and who is in it.
2. **Rare things count more.** Two heist films have more in common than two dramas, because nearly everything is a drama.
3. **Your taste is all your fingerprints added up:**

| You did this | What it does |
|---|---|
| Finished a film | Counts fully |
| Made it a favourite | Counts one and a half times |
| Watched part of it | Counts a bit less |
| Stopped early and didn't come back for two weeks | Counts a little *against* that kind |
| Watched more episodes of a show | Counts more with each one, up to a limit |
| Watched it five months ago | Counts half |

4. **Every title you haven't seen is compared with your taste.** Good ratings, new titles and the next part of a series you started get a small push.
5. **It mixes things up.** Each pick lowers the ones that look just like it, so you don't get ten of the same.
6. **Of a film series you only get the first part you haven't seen.** Nobody wants to start with part three.

It gets better the more you watch.

**Good information matters.** Genres and tags come from Jellyfin. If your films have none, there's nothing to compare. **Edit metadata** on a film shows what it has.

### Who sees what

- **Jellyfin's own rules come first.** Libraries, age limits and blocked tags work as before. A title somebody may not see is never in their rows.
- **You only get your own rows.** You have to be signed in, and there's no way to ask for somebody else's.
- **One thing to know:** an account with an age limit also gets children's titles that others in the house have watched. At home, children often watch on their parents' account.

## Does it send anything anywhere?

No. It only reads what your Jellyfin already knows, and works everything out on your own server.

The rows are worked out again every 15 minutes at most. New films join in within three hours, or right away when you restart Jellyfin.

## Does it change my Jellyfin?

It changes no film, no file and none of your settings. It only adds one line to the web page while the page is being sent, through the plugin [File Transformation](https://github.com/IAmParadox27/jellyfin-plugin-file-transformation). If something goes wrong, the home screen stays the way Jellyfin made it.

## Take it off again

**Dashboard → Plugins → For You Rows → Uninstall**, then restart Jellyfin. Everything is back to how it was.

## It doesn't work?

| What you see | What to do |
|---|---|
| No new rows at all | Is **File Transformation** installed too? Both have to be there, and Jellyfin has to be restarted after that |
| Still nothing | Reload the page with Ctrl + F5. Browsers keep the old page for a while |
| Only "Best rated, not seen yet" | Watch three titles, or mark some as played |
| "Because you watched" is missing | It needs at least five titles that really look alike. In a small library there often aren't any |
| Strange suggestions | Look at the genres and tags of those films. Wrong ones give wrong suggestions |

## What isn't tested

- **Only Jellyfin 12.4.** Plugins are made for one version. After a big Jellyfin update this one has to be built again.
- **It shows in the browser and in the Jellyfin app for Android.** Apps that draw their own home screen, like Swiftfin on Apple TV, don't show it.
- **Children's titles are recognised by American ratings** (G, PG, TV-Y) and the genre Family. Ratings from other countries aren't.
- **The row names are only in English.**
- **Really big libraries.** I use it with about 250 films and shows, not with thousands.

## What's coming

This project isn't abandoned. It runs on my own server, and this is what I want next.

- **A settings page:** choose which rows you want, and how many.
- **Row names in other languages.**
- **Ratings from other countries.**
- **"Not interested":** a way to say no to a title.

What changed so far is in the [list of changes](CHANGELOG.md).

## Can I help?

**Ideas and bug reports: yes, please.** [Open an issue](https://github.com/AskewMisins/jellyfin-for-you-rows/issues) and tell me what you miss or what went wrong. Found a weak spot? [Tell me in private](SECURITY.md).

**Code: not for now.** This runs inside your Jellyfin. I don't want to answer for something a stranger hid in it, so I don't take code from others. That's no judgement about you.

**Want to do it your own way?** Go ahead. Make your own copy, change it and share it.

## For programmers

| Part | What it is |
|---|---|
| `src/Library.cs` | Makes the fingerprints |
| `src/WatchHistory.cs` | What somebody watched, and how much it says |
| `src/Recommender.cs` | Chooses the rows |
| `src/RowsController.cs`, `src/rows.js` | Gives the rows to the page, and draws them |
| `src/HomePage.cs` | Adds the script through File Transformation |
| `manifest.json` | What Jellyfin reads when you add the address |
| `tests/` | A library of films that don't exist, and a test with four made-up people |

- **Build it:** `bash build.sh`. It uses Docker, so there's nothing to install. The result is in `out/`.
- **Another Jellyfin version:** change `JellyfinVersion` in `src/ForYouRows.csproj` and build again.
- **Test it:** make the library with `tests/make_library.py`, start an **empty** Jellyfin with it in `/media`, then run `tests/try_it.py`. Never use that on your own Jellyfin.

## How it was made

I'm not a programmer. I decided what the rows should do and feel like, used them at home and sent it back when the suggestions were silly. [Claude](https://claude.com/claude-code) wrote the code.

The films, shows and people in the pictures are made up.

## Free to use

The code is under the [MIT licence](LICENSE): use it, change it, share it. The finished plugin file is built together with Jellyfin's own parts, and those are GPLv3, so the file falls under **GPLv3**.

This isn't an official Jellyfin project. Jellyfin belongs to the [people who make it](https://jellyfin.org), and File Transformation to [IAmParadox27](https://github.com/IAmParadox27).
