import os
import requests
import plistlib
import xml.etree.ElementTree as ET
from xml.dom import minidom
from datetime import datetime
import re
import json
import yaml
from collections import defaultdict
import pytz
import hashlib
import logging

from log_utils import setup_logging, gh_group, gh_endgroup, gh_error
setup_logging()

# Define the Eastern Time Zone
eastern = pytz.timezone('US/Eastern')

def etree_to_dict(t):
    d = {t.tag: {} if t.attrib else None}
    children = list(t)
    if children:
        dd = defaultdict(list)
        for dc in map(etree_to_dict, children):
            for k, v in dc.items():
                dd[k].append(v)
        d = {t.tag: {k: v[0] if len(v) == 1 else v for k, v in dd.items()}}
    if t.attrib:
        d[t.tag].update(('@' + k, v) for k, v in t.attrib.items())
    if t.text:
        text = t.text.strip()
        if children or t.attrib:
            if text:
                d[t.tag]['#text'] = text
        else:
            d[t.tag] = text
    return d

def update_last_updated_in_xml(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()

    last_updated = root.find("last_updated")
    if last_updated is None:
        last_updated = ET.Element("last_updated")
        root.insert(0, last_updated)

    last_updated.text = datetime.now(eastern).strftime('%B %d, %Y %I:%M %p %Z')

    xml_str = ET.tostring(root, encoding='utf-8')
    pretty_xml_str = minidom.parseString(xml_str).toprettyxml(indent="  ")
    pretty_xml_str = "\n".join([line for line in pretty_xml_str.split("\n") if line.strip()])

    with open(file_path, "w") as file:
        file.write(pretty_xml_str)
    logging.info(f"Updated last_updated in {file_path}")

def fetch_edge_channel_version(url, channel):
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    releases = response.json()
    macos_releases = [release for release in releases[0]["Releases"] if release["Platform"] == "MacOS"]

    if not macos_releases:
        logging.warning(f"No MacOS releases found for {channel}.")
        return None

    latest_release = max(macos_releases, key=lambda x: x["PublishedTime"])

    artifact = next((a for a in latest_release["Artifacts"] if a["ArtifactName"] == "pkg"), None)
    location = artifact["Location"] if artifact else "N/A"

    return {
        "channel": channel,
        "date": datetime.strptime(latest_release["PublishedTime"], '%Y-%m-%dT%H:%M:%S').astimezone(eastern).strftime('%B %d, %Y %I:%M %p %Z'),
        "location": location,
        "version": latest_release["ProductVersion"]
    }

def generate_hashes(location_url):
    try:
        response = requests.get(location_url, stream=True, timeout=120)
        response.raise_for_status()

        sha1 = hashlib.sha1()
        sha256 = hashlib.sha256()

        for chunk in response.iter_content(chunk_size=8192):
            sha1.update(chunk)
            sha256.update(chunk)

        return sha1.hexdigest(), sha256.hexdigest()
    except Exception as e:
        logging.error(f"Error generating hashes for {location_url}: {e}")
        return "N/A", "N/A"

def should_update_channel(global_file, channel_name, channel_date):
    if not os.path.isfile(global_file):
        logging.warning(f"Global file does not exist -- will create for {channel_name}")
        return True

    try:
        tree = ET.parse(global_file)
        root = tree.getroot()

        for version in root.findall("Version"):
            name = version.find("Name")
            last_update = version.find("Last_Update")
            if name is not None and name.text == channel_name:
                if last_update is not None and last_update.text == channel_date:
                    return False
                return True

        logging.warning(f"{channel_name} not found in global file -- adding")
        return True
    except Exception as e:
        logging.error(f"Error checking global file for {channel_name}: {e}")
        return True

def update_global_file(global_file, info_list):
    if not os.path.isfile(global_file):
        logging.warning(f"Global file does not exist -- creating new")
        create_insider_versions_xml(info_list, global_file)
    else:
        tree = ET.parse(global_file)
        root = tree.getroot()

        for info in info_list:
            updated = False
            for version in root.findall("Version"):
                name = version.find("Name")
                if name is not None and name.text == info["channel"]:
                    version.find("Version").text = info["version"]
                    version.find("Full_Update_Download").text = info["location"]
                    sha1, sha256 = generate_hashes(info["location"])
                    version.find("Full_Update_Sha1").text = sha1
                    version.find("Full_Update_Sha256").text = sha256
                    version.find("Last_Update").text = info["date"]
                    updated = True
                    logging.info(f"Updated {info['channel']}: v{info['version']}")
                    break

            if not updated:
                entry = ET.SubElement(root, "Version")
                ET.SubElement(entry, "Name").text = info["channel"]
                ET.SubElement(entry, "Version").text = info["version"]
                ET.SubElement(entry, "Application_ID").text = "EDGE01"
                ET.SubElement(entry, "Application_Name").text = "Microsoft Edge.app"
                ET.SubElement(entry, "CFBundleVersion").text = "com.microsoft.edgemac"
                ET.SubElement(entry, "Full_Update_Download").text = info["location"]
                sha1, sha256 = generate_hashes(info["location"])
                ET.SubElement(entry, "Full_Update_Sha1").text = sha1
                ET.SubElement(entry, "Full_Update_Sha256").text = sha256
                ET.SubElement(entry, "Last_Update").text = info["date"]
                logging.info(f"Added new channel {info['channel']}: v{info['version']}")

        last_updated = root.find("last_updated")
        if last_updated is None:
            last_updated = ET.SubElement(root, "last_updated")
        last_updated.text = datetime.now(eastern).strftime('%B %d, %Y %I:%M %p %Z')

        xml_str = ET.tostring(root, encoding='utf-8')
        pretty_xml_str = minidom.parseString(xml_str).toprettyxml(indent="  ")
        pretty_xml_str = "\n".join([line for line in pretty_xml_str.split("\n") if line.strip()])

        with open(global_file, "w") as file:
            file.write(pretty_xml_str)
        logging.info(f"Wrote {global_file}")

    # Generate JSON and YAML from the written XML
    json_file = global_file.replace(".xml", ".json")
    yaml_file = global_file.replace(".xml", ".yaml")
    convert_xml_to_json(global_file, json_file)
    convert_xml_to_yaml(global_file, yaml_file)

def create_insider_versions_xml(info_list, output_file):
    root = ET.Element("EdgeInsiderVersions")
    
    # Add last_updated element
    last_updated = ET.SubElement(root, "last_updated")
    last_updated.text = datetime.now(eastern).strftime('%B %d, %Y %I:%M %p %Z')
    
    for info in info_list:
        entry = ET.SubElement(root, "Version")
        ET.SubElement(entry, "Name").text = info["channel"]
        ET.SubElement(entry, "Version").text = info["version"]
        ET.SubElement(entry, "Application_ID").text = "EDGE01"
        ET.SubElement(entry, "Application_Name").text = "Microsoft Edge.app"
        ET.SubElement(entry, "CFBundleVersion").text = "com.microsoft.edgemac"
        ET.SubElement(entry, "Full_Update_Download").text = info["location"]
        
        # Generate hashes for the location URL
        sha1, sha256 = generate_hashes(info["location"])
        ET.SubElement(entry, "Full_Update_Sha1").text = sha1
        ET.SubElement(entry, "Full_Update_Sha256").text = sha256
        
        ET.SubElement(entry, "Last_Update").text = info["date"]
    
    xml_str = ET.tostring(root, encoding='utf-8')
    pretty_xml_str = minidom.parseString(xml_str).toprettyxml(indent="  ")

    with open(output_file, "w") as file:
        file.write(pretty_xml_str)
    logging.info(f"Created {output_file}")

def convert_xml_to_json(xml_file, json_file):
    tree = ET.parse(xml_file)
    data_dict = etree_to_dict(tree.getroot())
    with open(json_file, "w") as file:
        json.dump(data_dict, file, indent=4)
    logging.info(f"Wrote {json_file}")

def convert_xml_to_yaml(xml_file, yaml_file):
    tree = ET.parse(xml_file)
    data_dict = etree_to_dict(tree.getroot())

    # Preserve desired key order for EdgeLatestVersions
    if "EdgeLatestVersions" in data_dict:
        ev = data_dict["EdgeLatestVersions"]
        data_dict = {"EdgeLatestVersions": {
            "last_updated": ev.get("last_updated", ""),
            "Version": ev.get("Version", [])
        }}

    with open(yaml_file, "w") as file:
        yaml.dump(data_dict, file, default_flow_style=False, sort_keys=False)
    logging.info(f"Wrote {yaml_file}")

def convert_plist_to_json(xml_file, json_file):
    try:
        with open(xml_file, 'rb') as file:
            plist_data = plistlib.load(file)
        output_data = {
            "last_updated": datetime.now(eastern).strftime('%B %d, %Y %I:%M %p %Z'),
            "plist_data": plist_data
        }
        with open(json_file, 'w') as f:
            json.dump(output_data, f, indent=2, default=str)
        logging.info(f"Wrote {json_file}")
    except Exception as e:
        logging.error(f"Error converting plist to JSON: {e}")

def convert_plist_to_yaml(xml_file, yaml_file):
    try:
        with open(xml_file, 'rb') as file:
            plist_data = plistlib.load(file)
        output_data = {
            "last_updated": datetime.now(eastern).strftime('%B %d, %Y %I:%M %p %Z'),
            "plist_data": plist_data
        }
        with open(yaml_file, 'w') as f:
            yaml.dump(output_data, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
        logging.info(f"Wrote {yaml_file}")
    except Exception as e:
        logging.error(f"Error converting plist to YAML: {e}")

if __name__ == "__main__":
    logging.info("Starting Edge version update process")
    channels = {
        "current": "https://edgeupdates.microsoft.com/api/products/stable",
        "canary": "https://edgeupdates.microsoft.com/api/products/canary",
        "dev": "https://edgeupdates.microsoft.com/api/products/dev",
        "beta": "https://edgeupdates.microsoft.com/api/products/beta"
    }

    output_dir = os.path.join(os.getcwd(), "latest_raw_files")
    os.makedirs(output_dir, exist_ok=True)
    global_file = os.path.join(output_dir, "macos_standalone_edge_all.xml")

    info_list = []
    for channel, url in channels.items():
        gh_group(f"Edge {channel}")
        try:
            info = fetch_edge_channel_version(url, channel)
            if info:
                if should_update_channel(global_file, channel, info["date"]):
                    info_list.append(info)
                    logging.info(f"{channel}: v{info['version']} -- needs update")
                else:
                    logging.info(f"{channel}: v{info['version']} -- up to date")
            else:
                logging.warning(f"{channel}: no data fetched")
        except Exception as e:
            gh_error(f"Failed to fetch {channel}: {e}")
        gh_endgroup()

    if info_list:
        logging.info(f"Updating {len(info_list)} channel(s)...")
        update_global_file(global_file, info_list)
    else:
        logging.info("No updates needed for any channel")
        if os.path.isfile(global_file):
            update_last_updated_in_xml(global_file)
            convert_xml_to_json(global_file, global_file.replace(".xml", ".json"))
            convert_xml_to_yaml(global_file, global_file.replace(".xml", ".yaml"))
    logging.info("Edge version update process completed")