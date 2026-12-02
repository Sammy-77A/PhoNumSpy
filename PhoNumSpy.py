import phonenumbers
import requests
import pyfiglet
import time
import sys
from phonenumbers.phonenumberutil import region_code_for_number
from phonenumbers import geocoder, carrier, timezone
import os
from search_backends import search, active_engine, available_backends, BackendError
print("\n")
Ascii_Art = pyfiglet.figlet_format("PhoNumSpy")
print(Ascii_Art)
version = "Version 1.0"
print(version)
engines = available_backends()
print(f"Search backend: {engines[0] if engines else 'none configured'}")
if len(engines) > 1:
    print(f"Fallbacks: {', '.join(engines[1:])}")
print("\n")
time.sleep(1)

def safe_search(term, limit=10):
    """Run one query, returning [] instead of crashing when search is blocked."""
    try:
        return search(term, limit)
    except BackendError as exc:
        print(f"[-] Search unavailable for {term!r}: {exc}")
        return []


def number_forms(maininput):
    """The digit strings that count as a real hit for this number.

    Search engines happily match fragments of a number (an eBay item id that
    shares a few digits), so every result is checked against these forms before
    it is reported.
    """
    digits = "".join(ch for ch in maininput if ch.isdigit())
    forms = {digits}
    if digits.startswith("00"):
        forms.add(digits[2:])
    if len(digits) > 9:
        forms.add(digits[-9:])  # national part without the trunk/country prefix
    return {form for form in forms if len(form) >= 9}


def mentions_number(url, forms):
    """True when the URL actually contains the number, not just similar digits."""
    url_digits = "".join(ch for ch in url if ch.isdigit())
    return any(form in url_digits for form in forms)

TARGETS_FILE = "targets.txt"


def read_targets_file(path=TARGETS_FILE):
    """Numbers from targets.txt: one per line, blank lines and # comments ignored."""
    if not os.path.exists(path):
        return []
    numbers = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            entry = line.strip()
            if entry and not entry.startswith("#"):
                numbers.append(entry)
    return numbers


def choose_target():
    """Command line wins, then targets.txt, then an interactive prompt."""
    from_args = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    if from_args:
        if len(from_args) > 1:
            print(f"[!] Only the first number is used; ignoring {from_args[1:]}")
        print(f"[+] Target from command line: {from_args[0]}")
        return from_args[0]

    from_file = read_targets_file()
    if from_file:
        if len(from_file) > 1:
            print(f"[!] {TARGETS_FILE} has {len(from_file)} numbers; using the first.")
        print(f"[+] Target from {TARGETS_FILE}: {from_file[0]}")
        return from_file[0]

    print(f"[i] No {TARGETS_FILE} found (or it is empty); asking instead.")
    return input(
        "Input the target phone number using this format: +(prefix)(phonenumber) ES: +447455869664\n-->"
    )


maininput = choose_target()
lookuptarget = maininput.strip("+")
forms = number_forms(maininput)
fileoutput = open(f"{maininput}_results.txt", "w")
fileoutput.write("\n")
fileoutput.write(Ascii_Art)
fileoutput.write("\n")
fileoutput.write("\n")
fileoutput.write(version)
fileoutput.write("\n")
fileoutput.write("\n")
print("\n")
print("-------------------------")
print("Target:" + maininput)
print("-------------------------")
print("\n")
print("Processing...")
print("\n")
fileoutput.write("-------------------------")
fileoutput.write("\n")
fileoutput.write(f"Target: {maininput}")
fileoutput.write("\n")
fileoutput.write("-------------------------")
fileoutput.write("\n")
fileoutput.write("\n")
fileoutput.write("Processing...")
fileoutput.write("\n")
fileoutput.write("\n")
print("-------------------------")
print("Phone Number Informations")
print("-------------------------")
print("\n")
target = phonenumbers.parse(maininput)
TZ = timezone.time_zones_for_number(target)
print("Location: ", TZ)
CC = region_code_for_number(target)
print("Country Code: ", CC)
CR = carrier.name_for_number(target, CC)
print("Carrier: ", CR)
fileoutput.write("-------------------------")
fileoutput.write("\n")
fileoutput.write("Phone Number Informations")
fileoutput.write("\n")
fileoutput.write("-------------------------")
fileoutput.write("\n")
fileoutput.write("\n")
fileoutput.write("Location: ")
fileoutput.write(str(TZ))
fileoutput.write("\n")
fileoutput.write("Country Code: ")
fileoutput.write(str(CC))
fileoutput.write("\n")
fileoutput.write("Carrier: ")
fileoutput.write(str(CR))
fileoutput.write("\n")
fileoutput.write("\n")
print("\n")
print("--------------------------")
print("Phone Number Web Footprint")
print("--------------------------")
print("\n")
fileoutput.write("--------------------------")
fileoutput.write("\n")
fileoutput.write("Phone Number Web Footprint")
fileoutput.write("\n")
fileoutput.write("--------------------------")
fileoutput.write("\n")
fileoutput.write("\n")
footprint_hits = []
for footprintsearch in safe_search(lookuptarget, 10):
    if mentions_number(footprintsearch, forms):
        footprint_hits.append(footprintsearch)
        print(f"[+] Result found on: {footprintsearch}")
        fileoutput.write(f"{footprintsearch}\n")
if not footprint_hits:
    print("[-] No web footprint found")
    fileoutput.write("[-] No web footprint found")
print("\n")
print("--------------------------------------------------")
print("Targeted Searches on Online Phone Number Providers")
print("--------------------------------------------------")
print("\n")
fileoutput.write("\n")
fileoutput.write("------------------------------------------------")
fileoutput.write("\n")
fileoutput.write("Targeted Searches on Onine Phone Number Provider")
fileoutput.write("\n")
fileoutput.write("------------------------------------------------")
fileoutput.write("\n")
fileoutput.write("\n")

with open("websites.txt", "r") as extractedwebsites:
    extractedwebsitesread = extractedwebsites.read()
    varwebsites = extractedwebsitesread.splitlines()

i = 0
query = ""
site_hits = 0
while i < len(varwebsites):
    query = f"site:{varwebsites[i]} {lookuptarget}"
    for querysearch in safe_search(query, 5):
        if not mentions_number(querysearch, forms):
            continue
        site_hits += 1
        print(f"[+] Result found: {querysearch}")
        fileoutput.write(f"{querysearch}\n")
    i += 1
if site_hits == 0:
    print("[-] No result found")
    fileoutput.write("[-] No result found")
print("\n")
print(Ascii_Art)
print("\n")
fileoutput.write("\n")
fileoutput.write("\n")
fileoutput.write(Ascii_Art)
fileoutput.write("\n")
fileoutput.write("\n")
fileoutput.write(version)
fileoutput.write("\n")
fileoutput.write("\n")
fileoutput.close()

filepath = os.getcwd()
filename = f"{maininput}_results.txt"
print(f"{maininput} Logs saved in {filepath} as '{filename}'")
