# PhoNumSpy
PhoNumSpy is an intelligence (OSINT) information gathering tool used to get the main informations about a phone number like Location, Country Code, City and Carrier; the algorithm performs a Web Footprint, a Social Network Footprint Search and a Targeted Search on all the Temporary Phone Number Providers on the Internet.
# Features
• Phone Number Main Informations

• Phone Number Web Footprint Search

• Phone Numebr Social Network Footprint

• Phone Number Targeted Search on all the Temporary Phone Number Providers on the Internet

• TXT Output
# Installation
```
# git clone
git clone https://github.com/CyberNDR/PhoNumSpy.git

# change from current directory to PhoNumSpy
cd PhoNumSpy

# install requirements
pip install -r requirements.txt

# run the program
python PhoNumSpy.py
```

# Setting the target number

The tool takes a number three ways, in this order of precedence:

1. **Command line** — `python PhoNumSpy.py +16502530000`
2. **`targets.txt`** — one number per line, blank lines and `#` comments
   ignored. Copy `targets.example.txt` to `targets.txt` and put your number in
   it. Only the first number is used; the file is gitignored so your test
   numbers never get committed.
3. **Interactive prompt** — used when neither of the above has a number.

```
# targets.txt
+16502530000
```

Run it without typing a number and it picks up whatever is in the file:

```
python PhoNumSpy.py
```

# Reading the results

Every result is checked before it is reported: the URL must contain the number
itself (full international digits, or the 9-digit national part), because search
engines otherwise match lookalike fragments and return things like eBay item ids
or a USPS tracking page. A section that says `[-] No web footprint found` or
`[-] No result found` means nothing on the web references this number, which is
the normal case for a private mobile number.

What the tool does **not** see: pages that mention the number only in their body
text rather than in the URL. Finding those needs each result page to be fetched
and searched, which is slower and more likely to be blocked.

# Search backends

Searches run through whichever provider is configured, in this order:

| Backend | Credentials | Allowance |
| --- | --- | --- |
| Brave Search API | `BRAVE_API_KEY` | `$5` monthly credit = ~1,000 queries; **credit card required** |
| Google Programmable Search | `GOOGLE_API_KEY` + `GOOGLE_CSE_ID` | 100 queries/day free, no card |
| DuckDuckGo | none needed | no quota, but throttled and less reliable |

With no keys set it uses DuckDuckGo. If a configured backend errors (bad key,
quota, rate limit) it falls through to the next one, so a single provider can
never stop a run.

```
# force one backend, or set a custom fallback order
set PHONUMSPY_ENGINE=brave
set PHONUMSPY_ENGINE=google,ddg

# query every configured backend and merge the results (uses quota faster)
set PHONUMSPY_SEARCH_MODE=all
```

Each run spends one query for the footprint plus one per line in
`websites.txt` (14 by default), so about 15 queries per run.

## Notes on this fork

The upstream script could not run as published: it imported
`googlesearch-python` (a syntax error), listed `time` and the removed
`googlesearch` package in `requirements.txt`, and called the old 1.0 search API.
Those are fixed here, and search now goes through `search_backends.py`.

