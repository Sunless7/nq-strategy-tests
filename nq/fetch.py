# Downloads new NQ prices from Databento, for paper trading only. It uses the free credit and has its own limits,
# so that it can never cost real money. Asking for a price is free, only the download itself costs credit.
import base64
import ctypes
import getpass
import json
import os
import shutil
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from . import prices, settings as S

LAST_DAY = "2027-04-30"   # The credit ends 6 months after signing up, in June 2027 or later. Stops well before that
MOST_AT_ONCE = 0.10       # Dollars for one download
MOST_A_MONTH = 0.50       # Dollars in one calendar month
DAYS_AT_ONCE = 7          # Two weeks can cost 13 cents around a contract change
FIRST = datetime(2026, 12, 20, 23)  # UTC. Sunday 18:00 in New York. A few days are in the journal too, to compare

ADDRESS = "https://hist.databento.com/v0/"
WHAT = {"dataset": "GLBX.MDP3", "symbols": "NQ.FUT", "stype_in": "parent", "schema": "ohlcv-1m"}
KEY = S.HERE / "databento-key.bin"
HOME = S.HERE / "prices" / "new"
RAW, NEW_PRICES, SPENT = HOME / "raw", HOME / "NQ_1m", HOME / "spent.json"
FORMAT = "%Y%m%dT%H%M"


# ---------- The key ----------

class Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("data", ctypes.POINTER(ctypes.c_char))]


def windows_lock(data, lock):  # Windows itself locks it, so only this Windows account on this computer can open it
    start, end = Blob(len(data), ctypes.create_string_buffer(data, len(data))), Blob()
    act = ctypes.windll.crypt32.CryptProtectData if lock else ctypes.windll.crypt32.CryptUnprotectData
    if not act(ctypes.byref(start), None, None, None, None, 1, ctypes.byref(end)):
        raise prices.PriceProblem("Windows could not open the saved key. Run: py run.py key")
    try:
        return ctypes.string_at(end.data, end.size)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(end.data, ctypes.c_void_p))


def save_key():
    print("Paste your Databento API key and press Enter. You won't see it on the screen.")
    key = getpass.getpass("Key: ").strip()
    if not key.startswith("db-") or len(key) != 32:
        raise prices.PriceProblem("That doesn't look like a Databento key. It starts with db- and has 32 characters.")
    available(key)  # Free. Stops here if Databento doesn't accept it
    KEY.write_bytes(windows_lock(key.encode(), True))
    print("The key works and is saved. Nothing was downloaded.")


def read_key():
    if not KEY.exists():
        raise prices.PriceProblem("There is no Databento key yet. Run: py run.py key")
    return windows_lock(KEY.read_bytes(), False).decode()


# ---------- Databento ----------

def ask(key, name, values, target=None):  # target: a file for the answer. Only a download has one
    data = urllib.parse.urlencode(values)
    request = urllib.request.Request(ADDRESS + name + ("" if target else "?" + data), data.encode() if target else None)
    request.add_header("Authorization", "Basic " + base64.b64encode(f"{key}:".encode()).decode())
    try:
        with urllib.request.urlopen(request, timeout=120) as answer:
            if not target:
                return json.loads(answer.read())
            with open(target, "wb") as file:
                shutil.copyfileobj(answer, file)
    except urllib.error.HTTPError as error:
        why = {401: "Databento does not accept the key. Run: py run.py key", 402: "Databento says there is a problem with the payment details.",
               403: "The key is not allowed to do this."}.get(error.code, f"Databento answered with error {error.code}.")
        raise prices.PriceProblem(why + " Nothing was downloaded.") from None
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise prices.PriceProblem(f"Could not reach Databento ({type(error).__name__}). Try again later.") from None


def available(key):  # Until when there are prices, in UTC
    answer = ask(key, "metadata.get_dataset_range", {"dataset": WHAT["dataset"]})
    end = answer.get("schema", {}).get(WHAT["schema"], answer)["end"]
    return datetime.fromisoformat(end[:19])


# ---------- What to download ----------

def day_end(moment):  # The last 18:00 in New York at or before this moment. Then a futures day is complete
    moment = moment.replace(minute=0, second=0, microsecond=0)
    while prices.new_york(moment).hour != 18:
        moment -= timedelta(hours=1)
    return moment


def next_part(until):  # (start, end) of the next download, or None if there is nothing new
    done = [datetime.strptime(p.stem.split("_")[1], FORMAT) for p in RAW.glob("*_*.csv")]
    start = max(done, default=FIRST)
    end = day_end(min(until, start + timedelta(days=DAYS_AT_ONCE, hours=1)))
    return (start, end) if end > start else None


def check_cost(cost, spent, now):  # Stops everything if a limit would be passed
    month = sum(x["cost"] for x in spent if x["when"][:7] == f"{now:%Y-%m}")
    if not 0 <= cost <= MOST_AT_ONCE:
        raise prices.PriceProblem(f"Databento wants ${cost:.2f} for this download, more than the limit of ${MOST_AT_ONCE:.2f}. Nothing was downloaded.")
    if month + cost > MOST_A_MONTH:
        raise prices.PriceProblem(f"This would pass the limit of ${MOST_A_MONTH:.2f} a month. Nothing was downloaded.")


def download_all(now=None):  # One week at a time, until there is nothing new or a limit stops it
    while line := download(now):
        yield line


def download(now=None):  # Returns a line that says what was downloaded, or None if there is nothing new
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    if f"{now:%Y-%m-%d}" > LAST_DAY:
        raise prices.PriceProblem("The free Databento credit may end soon, so nothing is downloaded anymore. Add new prices to your journal by hand.")
    key = read_key()
    part = next_part(min(available(key), now))
    if not part:
        return None
    values = {**WHAT, "start": f"{part[0]:%Y-%m-%dT%H:%M}", "end": f"{part[1]:%Y-%m-%dT%H:%M}"}
    cost = float(ask(key, "metadata.get_cost", values))
    spent = json.loads(SPENT.read_text("utf-8")) if SPENT.exists() else []
    check_cost(cost, spent, now)
    RAW.mkdir(parents=True, exist_ok=True)
    # Written down before the download, so a download that breaks off counts too
    SPENT.write_text(json.dumps(spent + [{"when": f"{now:%Y-%m-%d %H:%M}", "start": values["start"], "end": values["end"], "cost": cost}], indent=1), "utf-8")
    temp = RAW / "download.tmp"
    ask(key, "timeseries.get_range", {**values, "encoding": "csv", "pretty_px": "true", "pretty_ts": "true", "map_symbols": "true"}, temp)
    with open(temp, encoding="utf-8") as file:
        if not {"ts_event", "open", "high", "low", "close", "volume", "symbol"} <= set(file.readline().strip().split(",")):
            raise prices.PriceProblem("Databento sent something that is not a price file. It was not used.")
    os.replace(temp, RAW / f"{part[0]:{FORMAT}}_{part[1]:{FORMAT}}.csv")
    days = rebuild()
    return f"Downloaded {values['start'][:10]} to {values['end'][:10]} for ${cost:.3f} of free credit. {days} days of new prices in total."


def rebuild():  # Reads all downloads together, so a contract change between two of them is seen
    together = HOME / "together.tmp"
    head = None
    with open(together, "w", encoding="utf-8", newline="") as out:
        for path in sorted(RAW.glob("*_*.csv")):
            with open(path, encoding="utf-8") as file:
                first = file.readline()
                if head not in (None, first):
                    raise prices.PriceProblem(f"{path.name} has other columns than the first file.")
                if head is None:
                    out.write(first)
                    head = first
                shutil.copyfileobj(file, out)
    try:
        return prices.import_csv(together, NEW_PRICES)[1]
    finally:
        together.unlink()
