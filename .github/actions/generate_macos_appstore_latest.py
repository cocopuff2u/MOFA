import requests
import json
import xml.etree.ElementTree as ET
from datetime import datetime
import logging
from xml.dom.minidom import parseString
import pytz
import yaml
from collections import defaultdict, OrderedDict
import os

from log_utils import setup_logging, gh_group, gh_endgroup, gh_error
setup_logging()

def get_current_date_time():
    """
    Get the current date and time in Eastern Time.

    Returns:
        str: The formatted date and time.
    """
    # Get current UTC time and convert it to Eastern Time (or any other timezone)
    utc_now = datetime.now(pytz.utc)  # Get current UTC time with tz info
    eastern_time = utc_now.astimezone(pytz.timezone('US/Eastern'))  # Convert to Eastern Time

    # Format the date and time as needed (e.g., 12/06/2024 04:30 PM Eastern)
    formatted_date_time = eastern_time.strftime('%B %d, %Y %I:%M %p %Z')  # 'December 06, 2024 04:30 PM Eastern'

    return formatted_date_time

# Call the function to test it
last_update_date_time = get_current_date_time()
logging.info(f"Current date and time: {last_update_date_time}")

# Define common keys
common_keys = {
    "application_name": "trackName",
    "bundleId": "bundleId",
    "version": "version",
    "currentVersionReleaseDate": "currentVersionReleaseDate",
    "releaseNotes": "releaseNotes",
    "minimumOsVersion": "minimumOsVersion",
    "icon_image": "artworkUrl512",
    "app_store_url": "trackViewUrl"
}

# Define app-specific configurations
apps = {
    "MacOS Microsoft Word": {
        "url": "https://itunes.apple.com/search?term=microsoft-word&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft Excel": {
        "url": "https://itunes.apple.com/search?term=microsoft-excel&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft PowerPoint": {
        "url": "https://itunes.apple.com/search?term=microsoft-powerpoint&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft Outlook": {
        "url": "https://itunes.apple.com/search?term=microsoft-outlook&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft OneNote": {
        "url": "https://itunes.apple.com/search?term=microsoft-onenote&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft OneDrive": {
        "url": "https://itunes.apple.com/search?term=microsoft-onedrive&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS RMS Sharing": {
        "url": "https://itunes.apple.com/search?term=rms-sharing&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft Windows App": {
        "url": "https://itunes.apple.com/search?term=windows-app&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft To-Do": {
        "url": "https://itunes.apple.com/search?term=microsoft-to-do&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft CoPilot": {
        "url": "https://itunes.apple.com/search?term=microsoft-copilot&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft Azure VPN Client": {
        "url": "https://itunes.apple.com/search?term=azure-vpn-client&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Universal Print": {
        "url": "https://itunes.apple.com/search?term=universal-print&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft Rewards for Safari": {
        "url": "https://itunes.apple.com/search?term=microsoft-rewards-for-safari&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft Bing for Safari": {
        "url": "https://itunes.apple.com/search?term=microsoft-bing-for-safari&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft Accessory Updater": {
        "url": "https://itunes.apple.com/search?term=microsoft-accessory-updater&country=us&entity=macSoftware",
        "keys": common_keys
    },
    "MacOS Microsoft Cloud Switcher": {
        "url": "https://itunes.apple.com/search?term=microsoft-cloud-switcher&country=us&entity=macSoftware",
        "keys": common_keys
    }
}

# Ensure the output directory exists
output_dir = "latest_raw_files"
os.makedirs(output_dir, exist_ok=True)

from concurrent.futures import ThreadPoolExecutor, as_completed

FIELD_ORDER = ["application_name", "bundleId", "currentVersionReleaseDate", "icon_image",
               "minimumOsVersion", "releaseNotes", "version", "app_store_url"]

def fetch_app_data(url):
    response = requests.get(url, timeout=30)
    data = response.json()
    return data['results'][0] if 'results' in data and len(data['results']) > 0 else {}

def format_date(date_str):
    try:
        return datetime.strptime(date_str, '%Y-%m-%dT%H:%M:%SZ').strftime('%B %d, %Y')
    except ValueError:
        return date_str

def fetch_one(app_name, app_info):
    app_data = fetch_app_data(app_info["url"])
    record = {}
    for key in FIELD_ORDER:
        json_key = app_info["keys"][key]
        value = app_data.get(json_key, "NA")
        if key == "currentVersionReleaseDate" and value != "NA":
            value = format_date(value)
        record[key] = value
    return app_name, record

# Fetch all apps in parallel
logging.info(f"Fetching {len(apps)} macOS App Store apps in parallel...")
results = {}
with ThreadPoolExecutor(max_workers=8) as pool:
    futures = {pool.submit(fetch_one, name, info): name for name, info in apps.items()}
    for future in as_completed(futures):
        name = futures[future]
        try:
            app_name, record = future.result()
            results[app_name] = record
            logging.info(f"{app_name}: v{record.get('version', 'NA')}")
        except Exception as e:
            gh_error(f"Failed to fetch {name}: {e}")
            results[name] = {k: "NA" for k in FIELD_ORDER}

# Build XML in original app order
root = ET.Element("latest")
ET.SubElement(root, "last_updated").text = get_current_date_time()
for app_name in apps:
    record = results[app_name]
    package = ET.SubElement(root, "package")
    ET.SubElement(package, "name").text = app_name
    for key in FIELD_ORDER:
        ET.SubElement(package, key).text = record[key]

# Write XML
xml_str = ET.tostring(root, encoding='utf-8')
pretty_xml = parseString(xml_str).toprettyxml()
with open(os.path.join(output_dir, "macos_appstore_latest.xml"), "w", encoding="utf-8") as f:
    f.write(pretty_xml)
logging.info(f"XML output generated at: {os.path.join(output_dir, 'macos_appstore_latest.xml')}")

# Build YAML/JSON from in-memory tree
packages = []
for package in root.findall("package"):
    pkg = OrderedDict()
    pkg['name'] = package.find("name").text
    for field in FIELD_ORDER:
        el = package.find(field)
        pkg[field] = el.text if el is not None else "NA"
    packages.append(pkg)

output_data = OrderedDict([("last_updated", get_current_date_time()), ("packages", packages)])

with open(os.path.join(output_dir, "macos_appstore_latest.json"), "w", encoding="utf-8") as f:
    json.dump(output_data, f, indent=4)
logging.info(f"JSON output generated at: {os.path.join(output_dir, 'macos_appstore_latest.json')}")

class _OrderedDumper(yaml.Dumper):
    pass
_OrderedDumper.add_representer(OrderedDict, lambda d, data: d.represent_dict(data.items()))

with open(os.path.join(output_dir, "macos_appstore_latest.yaml"), "w", encoding="utf-8") as f:
    yaml.dump(output_data, f, Dumper=_OrderedDumper, default_flow_style=False, sort_keys=False)
logging.info(f"YAML output generated at: {os.path.join(output_dir, 'macos_appstore_latest.yaml')}")
