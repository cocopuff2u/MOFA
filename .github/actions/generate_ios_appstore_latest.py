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
    "iOS Microsoft Word": {
        "url": "https://itunes.apple.com/search?term=microsoft-word&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Excel": {
        "url": "https://itunes.apple.com/search?term=microsoft-excel&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft PowerPoint": {
        "url": "https://itunes.apple.com/search?term=microsoft-powerpoint&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Outlook": {
        "url": "https://itunes.apple.com/search?term=microsoft-outlook&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft OneNote": {
        "url": "https://itunes.apple.com/search?term=microsoft-onenote&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft OneDrive": {
        "url": "https://itunes.apple.com/search?term=microsoft-onedrive&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Windows App Mobile": {
        "url": "https://itunes.apple.com/search?term=windows-app-mobile&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Defender Security": {
        "url": "https://itunes.apple.com/search?term=microsoft-defender-security&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Copilot": {
        "url": "https://itunes.apple.com/search?term=microsoft-copilot&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Loop": {
        "url": "https://itunes.apple.com/search?term=microsoft-loop&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Warehouse Management": {
        "url": "https://itunes.apple.com/search?term=microsoft-warehouse-management&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Store Commerce": {
        "url": "https://itunes.apple.com/search?term=store-commerce&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Dynamics 365 Sales": {
        "url": "https://itunes.apple.com/search?term=dynamics-365-sales&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Lists": {
        "url": "https://itunes.apple.com/search?term=microsoft-lists&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Dynamics 365 Field Service": {
        "url": "https://itunes.apple.com/search?term=dynamics-365-field-service&country=us&entity=software",
        "keys": common_keys
    },
    ### These are constantly not available for App Store
    # "iOS Microsoft Dynamics 365 Remote Assist": {
    #     "url": "https://itunes.apple.com/search?term=dynamics-365-remote-assist&country=us&entity=software",
    #     "keys": common_keys
    # },
    # "iOS Microsoft Dynamics 365 Project Timesheet": {
    #     "url": "https://itunes.apple.com/search?term=dynamics-365-remote-assist&country=us&entity=software",
    #     "keys": common_keys
    # },
    "iOS Microsoft Viva Engage": {
        "url": "https://itunes.apple.com/search?term=viva-engage&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Whiteboard": {
        "url": "https://itunes.apple.com/search?term=whiteboard&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Edge AI Browser": {
        "url": "https://itunes.apple.com/search?term=edge-ai-browser&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Seeing AI": {
        "url": "https://itunes.apple.com/search?term=seeing-ai&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Planner": {
        "url": "https://itunes.apple.com/search?term=microsoft-planner&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Azure": {
        "url": "https://itunes.apple.com/search?term=microsoft-azure&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft To-Do": {
        "url": "https://itunes.apple.com/search?term=microsoft-to-do&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Teams": {
        "url": "https://itunes.apple.com/search?term=microsoft-teams&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Sharepoint": {
        "url": "https://itunes.apple.com/search?term=microsoft-sharepoint&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Dynamics 365 Business Central": {
        "url": "https://itunes.apple.com/search?term=dynamics-365-business-central&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Power Apps": {
        "url": "https://itunes.apple.com/search?term=power-apps&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Authenticator": {
        "url": "https://itunes.apple.com/search?term=microsoft-authenticator&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Advertising": {
        "url": "https://itunes.apple.com/search?term=microsoft-advertising&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Lens PDF Scanner": {
        "url": "https://itunes.apple.com/search?term=microsoft-lens-pdf-scanner&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Work Folders": {
        "url": "https://itunes.apple.com/search?term=work-folders&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Power BI": {
        "url": "https://itunes.apple.com/search?term=microsoft-power-bi&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft 365 Admin": {
        "url": "https://itunes.apple.com/search?term=microsoft-365-admin&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Intune Company Portal": {
        "url": "https://itunes.apple.com/search?term=intune-company-portal&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Azure Information Protection": {
        "url": "https://itunes.apple.com/search?term=azure-information-protection&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft 365 Office": {
        "url": "https://itunes.apple.com/search?term=microsoft-365-office&country=us&entity=software",
        "keys": common_keys
    },
    "iOS Microsoft Skype for Business": {
        "url": "https://itunes.apple.com/search?term=skype-for-business&country=us&entity=software",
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
logging.info(f"Fetching {len(apps)} iOS apps in parallel...")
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
with open(os.path.join(output_dir, "ios_appstore_latest.xml"), "w", encoding="utf-8") as f:
    f.write(pretty_xml)
logging.info(f"XML output generated at: {os.path.join(output_dir, 'ios_appstore_latest.xml')}")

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

with open(os.path.join(output_dir, "ios_appstore_latest.json"), "w", encoding="utf-8") as f:
    json.dump(output_data, f, indent=4)
logging.info(f"JSON output generated at: {os.path.join(output_dir, 'ios_appstore_latest.json')}")

class _OrderedDumper(yaml.Dumper):
    pass
_OrderedDumper.add_representer(OrderedDict, lambda d, data: d.represent_dict(data.items()))

with open(os.path.join(output_dir, "ios_appstore_latest.yaml"), "w", encoding="utf-8") as f:
    yaml.dump(output_data, f, Dumper=_OrderedDumper, default_flow_style=False, sort_keys=False)
logging.info(f"YAML output generated at: {os.path.join(output_dir, 'ios_appstore_latest.yaml')}")
