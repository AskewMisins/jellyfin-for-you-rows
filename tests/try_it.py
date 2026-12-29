#!/usr/bin/env python3
"""Sets up an EMPTY test Jellyfin with made-up people and checks what the plugin suggests.

    python3 try_it.py http://127.0.0.1:8296      never use this on your own Jellyfin

It needs the films of make_library.py in /media inside that Jellyfin.
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = sys.argv[1].rstrip("/")
PASSWORD = "only-for-the-test"
CLIENT = 'Client="test", Device="test", DeviceId="{}", Version="1"'


def call(path, body=None, token="", method=None, device="test"):
    headers = {"Content-Type": "application/json", "Authorization": "MediaBrowser " + CLIENT.format(device)}
    if token:
        headers["Authorization"] += f', Token="{token}"'
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data, headers, method=method or ("POST" if data else "GET"))
    with urllib.request.urlopen(request, timeout=30) as answer:
        text = answer.read()
    return json.loads(text) if text else None


def login(name):
    answer = call("/Users/AuthenticateByName", {"Username": name, "Pw": PASSWORD}, device=name)
    return answer["AccessToken"], answer["User"]["Id"]


def set_up():
    if call("/System/Info/Public")["StartupWizardCompleted"]:
        sys.exit("This Jellyfin is already in use. This test only works with an empty one.")
    call("/Startup/Configuration", {"UICulture": "en-US", "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en"})
    call("/Startup/User")
    call("/Startup/User", {"Name": "alex", "Password": PASSWORD})
    call("/Startup/Complete", {})
    admin, _ = login("alex")

    config = call("/System/Configuration", token=admin)
    call("/System/Configuration", {**config, "ServerName": "Home"}, admin)

    offline = [{"Type": kind, "MetadataFetchers": [], "ImageFetchers": []} for kind in ("Movie", "Series", "Season", "Episode")]
    for name, kind in (("Films", "movies"), ("Shows", "tvshows")):
        options = {"PathInfos": [{"Path": f"/media/{name}"}], "TypeOptions": offline, "EnableRealtimeMonitor": False}
        call(f"/Library/VirtualFolders?name={name}&collectionType={kind}&refreshLibrary=false", {"LibraryOptions": options}, admin)
    call("/Library/Refresh", {}, admin)
    time.sleep(3)
    for _ in range(90):
        scan = next(task for task in call("/ScheduledTasks", token=admin) if task["Key"] == "RefreshLibrary")
        if scan["State"] == "Idle" and call("/Items/Counts", token=admin)["MovieCount"] >= 50:
            break
        time.sleep(1)

    for name in ("sam", "nora", "mini"):
        user = call("/Users/New", {"Name": name, "Password": PASSWORD}, admin)
        if name == "mini":
            call(f"/Users/{user['Id']}/Policy", {**user["Policy"], "MaxParentalRating": 5}, admin)
    return admin


def watch(name, titles):
    token, user = login(name)
    items = call(f"/Items?userId={user}&recursive=true&includeItemTypes=Movie,Series", token=token)["Items"]
    ids = {item["Name"]: item for item in items}
    for title in titles:
        call(f"/UserPlayedItems/{ids[title]['Id']}?userId={user}", {}, token)
    return token


def rows(token):
    return {row["Title"]: [item["Name"] for item in row["Items"]] for row in call("/ForYouRows/Rows", token=token)}


def main():
    set_up()
    space = watch("alex", ["Orbit of Glass", "Signal Lost", "Copper Sky", "Moss and the Moon", "Captain Pancake", "The Sleepy Dragon", "Silver Tongue"])
    heist = watch("sam", ["Silver Tongue", "Eleven Keys", "Cold Harbour Road", "The Con Room"])
    new = watch("nora", [])
    child = watch("mini", [])
    failed = 0

    def check(what, good):
        nonlocal failed
        failed += not good
        print("ok  " if good else "FAIL", what)

    result = {name: rows(token) for name, token in (("alex", space), ("sam", heist), ("nora", new), ("mini", child))}
    for name, found in result.items():
        print(f"\n{name}")
        for title, names in found.items():
            print(f"  {title}: {', '.join(names)}")
    print()

    science = {"Red Dust Diary", "Gravity's Orchard", "The Last Relay", "Echo Protocol", "Hours Before Noon", "Tin Heart", "Dust Harbour", "The Ninth Colony", "Hollow Moon", "Machine Prayer", "Tide of Stars", "Yesterday Engine", "Station Eleven-B", "Robots Anonymous"}
    crime = {"The Velvet Safe", "Queen of Counterfeits", "Blackwater Lane", "Five Honest Thieves", "The Night Cashier", "The Long Vault", "Last Train to Marrow", "A Quiet Ledger", "Harbour Street"}
    kids = {"Paper Boats", "Grandpa's Submarine", "Moss and the Moon", "Captain Pancake", "The Sleepy Dragon", "Little Lighthouse", "Button and Bee", "The Cloud Factory", "Hedgehog Express", "The Star Collector"}
    alex, sam = result["alex"], result["sam"]
    check("alex likes space: at least 4 of the first 5 are science fiction", len(science & set(alex["For you"][:5])) >= 4)
    check("sam likes heists: at least 3 of the first 5 are crime", len(crime & set(sam["For you"][:5])) >= 3)
    check("children's films don't end up in a grown-up's rows", not kids & {n for t, names in alex.items() if t != "Family night" for n in names})
    check("alex gets a Family night row with only children's films", set(alex.get("Family night", [])) and set(alex["Family night"]) <= kids)
    check("nothing alex has seen is suggested", not {"Orbit of Glass", "Signal Lost", "Moss and the Moon"} & {n for names in alex.values() for n in names})
    check("of a film series only the first unseen part", "The Long Vault 2" not in sam["For you"])
    check("Because you watched a heist film: only crime in it", set(alex.get("Because you watched Silver Tongue", ["none"])) <= crime | {"The Con Room", "Eleven Keys", "Cold Harbour Road", "The Long Vault 2"})
    check("nothing shows up twice", all(len(x) == len(set(x)) for x in ([n for names in r.values() for n in names] for r in (alex, sam))))
    check("somebody new gets the best rated ones", list(result["nora"]) == ["Best rated, not seen yet"])
    check("the child only gets children's films", {n for names in result["mini"].values() for n in names} <= kids and "Watch again" in result["mini"])
    try:
        call("/ForYouRows/Rows")
        check("without a login there are no rows", False)
    except urllib.error.HTTPError as error:
        check("without a login there are no rows", error.code == 401)
    page = urllib.request.urlopen(BASE + "/web/index.html", timeout=10).read().decode()
    check("the script is in the web page", "ForYouRows/rows.js" in page)
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
