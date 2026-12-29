#!/usr/bin/env python3
"""Makes a small library of films and shows that don't exist, to try the plugin without your own Jellyfin.

    python3 make_library.py <folder> [clip.mkv]      needs Pillow, and ffmpeg when you don't give a clip

Every film is the same clip: ten minutes of one colour.
"""
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

from paint import poster

# name, year, rating, score, genres, tags, director, actors, series of films
FILMS = [
    ("Orbit of Glass", 2021, "PG-13", 7.9, "Science Fiction,Drama", "space,loneliness,artificial intelligence", "Mara Lindqvist", "Tom Averill,Ines Roca", ""),
    ("The Ninth Colony", 2023, "PG-13", 7.6, "Science Fiction,Adventure", "space,colony,survival", "Mara Lindqvist", "Ines Roca,Dale Okoro", ""),
    ("Signal Lost", 2019, "R", 7.2, "Science Fiction,Thriller", "space,artificial intelligence,isolation", "Henrik Vale", "Tom Averill,Suri Pham", ""),
    ("Hollow Moon", 2022, "PG-13", 6.9, "Science Fiction,Mystery", "space,moon,isolation", "Henrik Vale", "Dale Okoro,Lena Marsh", ""),
    ("Copper Sky", 2020, "PG-13", 7.4, "Science Fiction,Adventure", "colony,desert planet,survival", "Priya Nand", "Suri Pham,Tom Averill", ""),
    ("Machine Prayer", 2024, "R", 7.8, "Science Fiction,Drama", "artificial intelligence,robot,future", "Priya Nand", "Ines Roca,Lena Marsh", ""),
    ("Tide of Stars", 2018, "PG-13", 7.0, "Science Fiction,Romance", "space,time travel", "Mara Lindqvist", "Lena Marsh,Dale Okoro", ""),
    ("Yesterday Engine", 2017, "PG-13", 7.7, "Science Fiction,Thriller", "time travel,future,robot", "Henrik Vale", "Suri Pham,Ines Roca", ""),
    ("The Long Vault", 2020, "R", 7.5, "Crime,Thriller", "heist,bank,team", "Oscar Brandt", "Viktor Hale,Nadia Cole", "9001"),
    ("The Long Vault 2", 2023, "R", 7.1, "Crime,Thriller", "heist,casino,team", "Oscar Brandt", "Viktor Hale,Nadia Cole", "9001"),
    ("Silver Tongue", 2019, "PG-13", 7.3, "Crime,Comedy", "heist,con artist", "Oscar Brandt", "Nadia Cole,Ben Achebe", ""),
    ("Last Train to Marrow", 2021, "R", 6.8, "Crime,Mystery", "detective,train,murder", "June Castell", "Viktor Hale,Rosa Quill", ""),
    ("Cold Harbour Road", 2016, "R", 7.9, "Crime,Drama", "detective,small town,murder", "June Castell", "Rosa Quill,Ben Achebe", ""),
    ("Eleven Keys", 2022, "PG-13", 7.0, "Crime,Thriller", "heist,museum,con artist", "June Castell", "Nadia Cole,Rosa Quill", ""),
    ("A Quiet Ledger", 2018, "R", 7.4, "Crime,Drama", "bank,con artist,small town", "Oscar Brandt", "Ben Achebe,Viktor Hale", ""),
    ("Paper Umbrella", 2020, "PG-13", 7.1, "Romance,Comedy", "wedding,small town", "Ada Winslow", "Clara Finch,Leo Tran", ""),
    ("Two Tickets South", 2023, "PG-13", 6.7, "Romance,Comedy", "road trip,summer", "Ada Winslow", "Leo Tran,Mina Sol", ""),
    ("The Baker's Letters", 2019, "PG-13", 7.3, "Romance,Drama", "letters,small town,bakery", "Ada Winslow", "Clara Finch,Mina Sol", ""),
    ("Slow Dance", 2021, "PG-13", 6.9, "Romance,Drama", "summer,dance", "Felix Moreau", "Mina Sol,Leo Tran", ""),
    ("The Attic Below", 2022, "R", 6.6, "Horror,Mystery", "haunted house,ghost", "Ivo Kern", "Greta Shaw,Paul Dent", ""),
    ("Whisper Lake", 2020, "R", 6.4, "Horror,Thriller", "lake,ghost,small town", "Ivo Kern", "Paul Dent,Greta Shaw", ""),
    ("Teeth of Winter", 2018, "R", 7.0, "Horror,Thriller", "snow,isolation,survival", "Ivo Kern", "Greta Shaw,Dale Okoro", ""),
    ("Moss and the Moon", 2021, "G", 7.8, "Family,Animation", "forest,friendship,animals", "Tilda Byrne", "Pip Rowan,Joy Ames", ""),
    ("Captain Pancake", 2022, "G", 7.2, "Family,Animation", "pirates,friendship,food", "Tilda Byrne", "Joy Ames,Sam Otter", ""),
    ("The Sleepy Dragon", 2019, "G", 7.5, "Family,Animation", "dragon,forest,magic", "Tilda Byrne", "Pip Rowan,Sam Otter", ""),
    ("Little Lighthouse", 2020, "G", 7.4, "Family,Animation", "lighthouse,friendship,animals", "Noel Park", "Joy Ames,Pip Rowan", ""),
    ("Button and Bee", 2023, "G", 7.1, "Family,Animation", "animals,garden,friendship", "Noel Park", "Sam Otter,Joy Ames", ""),
    ("The Cloud Factory", 2018, "G", 7.6, "Family,Animation", "magic,weather,friendship", "Noel Park", "Pip Rowan,Sam Otter", ""),
    ("Hedgehog Express", 2024, "G", 7.0, "Family,Animation", "train,animals,forest", "Tilda Byrne", "Sam Otter,Pip Rowan", ""),
    ("The Star Collector", 2017, "G", 7.3, "Family,Animation", "magic,stars,friendship", "Noel Park", "Joy Ames,Sam Otter", ""),
    ("Red Dust Diary", 2022, "PG-13", 7.2, "Science Fiction,Drama", "desert planet,colony,loneliness", "Priya Nand", "Ines Roca,Suri Pham", ""),
    ("Gravity's Orchard", 2024, "PG-13", 7.4, "Science Fiction,Drama", "space,colony,future", "Mara Lindqvist", "Lena Marsh,Tom Averill", ""),
    ("The Last Relay", 2016, "PG-13", 6.9, "Science Fiction,Thriller", "space,isolation,survival", "Henrik Vale", "Dale Okoro,Ines Roca", ""),
    ("Echo Protocol", 2021, "R", 7.0, "Science Fiction,Thriller", "artificial intelligence,robot", "Henrik Vale", "Suri Pham,Lena Marsh", ""),
    ("Hours Before Noon", 2023, "PG-13", 7.3, "Science Fiction,Mystery", "time travel,small town", "Priya Nand", "Tom Averill,Dale Okoro", ""),
    ("Tin Heart", 2018, "PG-13", 7.5, "Science Fiction,Drama", "robot,friendship,future", "Priya Nand", "Lena Marsh,Ines Roca", ""),
    ("Dust Harbour", 2020, "PG-13", 6.7, "Science Fiction,Adventure", "desert planet,survival,team", "Mara Lindqvist", "Dale Okoro,Suri Pham", ""),
    ("The Velvet Safe", 2021, "PG-13", 7.2, "Crime,Comedy", "heist,museum,team", "Oscar Brandt", "Nadia Cole,Viktor Hale", ""),
    ("Queen of Counterfeits", 2023, "R", 7.4, "Crime,Drama", "con artist,bank", "June Castell", "Rosa Quill,Nadia Cole", ""),
    ("Blackwater Lane", 2017, "R", 7.1, "Crime,Mystery", "detective,lake,murder", "June Castell", "Ben Achebe,Rosa Quill", ""),
    ("Five Honest Thieves", 2019, "PG-13", 7.6, "Crime,Comedy", "heist,casino,con artist", "Oscar Brandt", "Ben Achebe,Nadia Cole", ""),
    ("The Night Cashier", 2022, "R", 6.8, "Crime,Thriller", "bank,detective", "June Castell", "Viktor Hale,Ben Achebe", ""),
    ("Snow on Platform Six", 2018, "PG-13", 7.0, "Romance,Drama", "train,letters,snow", "Felix Moreau", "Clara Finch,Leo Tran", ""),
    ("Lemon Season", 2022, "PG-13", 6.8, "Romance,Comedy", "summer,bakery,road trip", "Felix Moreau", "Mina Sol,Clara Finch", ""),
    ("The House on Marrow Hill", 2023, "R", 6.7, "Horror,Mystery", "haunted house,small town", "Ivo Kern", "Paul Dent,Greta Shaw", ""),
    ("Paper Boats", 2016, "G", 7.2, "Family,Animation", "lake,friendship,summer", "Noel Park", "Pip Rowan,Joy Ames", ""),
    ("Grandpa's Submarine", 2021, "G", 7.4, "Family,Animation", "pirates,animals,adventure", "Tilda Byrne", "Sam Otter,Joy Ames", ""),
    ("Nothing But Net", 2022, "PG-13", 7.5, "Sport,Comedy", "basketball,team,small town", "Bo Larkin", "Ty Marsh,Coco Bell", ""),
    ("Third String", 2019, "PG-13", 7.2, "Sport,Drama", "basketball,team", "Bo Larkin", "Coco Bell,Ty Marsh", ""),
    ("The Goalkeeper's Cat", 2023, "PG-13", 7.7, "Sport,Comedy", "football,animals,small town", "Bo Larkin", "Ty Marsh,Leo Tran", ""),
]
SHOWS = [
    ("Station Eleven-B", 2021, "TV-14", 8.1, "Science Fiction,Drama", "space,isolation,team", "Mara Lindqvist", "Tom Averill,Lena Marsh"),
    ("Harbour Street", 2019, "TV-MA", 8.0, "Crime,Drama", "detective,murder,small town", "June Castell", "Rosa Quill,Viktor Hale"),
    ("Robots Anonymous", 2022, "TV-14", 7.7, "Science Fiction,Comedy", "robot,artificial intelligence", "Priya Nand", "Suri Pham,Dale Okoro"),
    ("The Con Room", 2020, "TV-14", 7.6, "Crime,Comedy", "con artist,heist,team", "Oscar Brandt", "Nadia Cole,Ben Achebe"),
]


def nfo(kind: str, name: str, year: int, rating: str, score: float, genres: str, tags: str, director: str, actors: str, series: str = "") -> str:
    def many(tag: str, values: str) -> str:
        return "".join(f"<{tag}>{escape(v)}</{tag}>" for v in values.split(","))

    people = "".join(f"<actor><name>{escape(a)}</name><type>Actor</type></actor>" for a in actors.split(","))
    maker = f"<director>{escape(director)}</director>" if kind == "movie" else f"<credits>{escape(director)}</credits>"
    collection = f"<collectionnumber>{series}</collectionnumber>" if series else ""
    return (
        f'<?xml version="1.0" encoding="utf-8"?><{kind}><title>{escape(name)}</title><year>{year}</year>'
        f"<premiered>{year}-06-01</premiered><mpaa>{rating}</mpaa><rating>{score}</rating><lockdata>true</lockdata>"
        f"<plot>This one doesn't exist. It was made up to try the plugin.</plot>"
        f"{many('genre', genres)}{many('tag', tags)}{maker}{people}{collection}</{kind}>"
    )


def clip_bytes(top: Path) -> bytes:
    if len(sys.argv) > 2:
        return Path(sys.argv[2]).read_bytes()
    file = top / "clip.mkv"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x203040:s=320x180:r=5:d=600",
         "-c:v", "libx264", "-preset", "ultrafast", "-crf", "45", str(file)], check=True)
    data = file.read_bytes()
    file.unlink()
    return data


def main() -> None:
    top = Path(sys.argv[1])
    top.mkdir(parents=True, exist_ok=True)
    clip = clip_bytes(top)
    for film in FILMS:
        folder = top / "Films" / f"{film[0]} ({film[1]})"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{folder.name}.mkv").write_bytes(clip)
        (folder / "movie.nfo").write_text(nfo("movie", *film))
        poster(film[0], folder / "poster.jpg")
        with Image.open(folder / "poster.jpg") as drawing:
            drawing.crop((0, 260, 600, 598)).resize((1280, 721)).save(folder / "backdrop.jpg")
    for show in SHOWS:
        folder = top / "Shows" / f"{show[0]} ({show[1]})"
        (folder / "Season 01").mkdir(parents=True, exist_ok=True)
        (folder / "tvshow.nfo").write_text(nfo("tvshow", *show))
        poster(show[0], folder / "poster.jpg")
        for number in range(1, 7):
            (folder / "Season 01" / f"{show[0]} S01E{number:02}.mkv").write_bytes(clip)
    print(len(FILMS), "films and", len(SHOWS), "shows in", top)


if __name__ == "__main__":
    main()
