import re
import logging
import requests
import whois
from colorama import init, Fore, Style
from termcolor import colored
import pystyle
import socket

# Initialize colorama
init(autoreset=True)

# Logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def is_valid_ip(ip):
    """
    Check if the given string is a valid IPv4 address.
    """
    pattern = r"^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$"
    if re.match(pattern, ip):
        octets = ip.split('.')
        return all(0 <= int(octet) <= 255 for octet in octets)
    return False


def get_ip_info(ip):
    """
    Get IP information from ip-api.com.
    """
    url = f"http://ip-api.com/json/{ip}"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to get data from ip-api.com: {e}")
        return {"status": "fail", "message": str(e)}


def get_additional_info(ip):
    """
    Get additional IP information from ipinfo.io.
    """
    ipinfo_url = f"https://ipinfo.io/{ip}/json"
    try:
        response = requests.get(ipinfo_url, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to get data from ipinfo.io: {e}")
        return {"error": str(e)}


def get_nearby_objects(lat, lon, radius):
    """
    Get nearby objects (nodes) using OpenStreetMap's Overpass API.
    """
    overpass_url = f"http://overpass-api.de/api/interpreter?data=[out:json];(node(around:{radius},{lat},{lon}););out;"
    try:
        response = requests.get(overpass_url, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to get data from Overpass API: {e}")
        return {"elements": []}


def get_whois_info(ip):
    """
    Get WHOIS information for the IP address.
    """
    try:
        return whois.whois(ip)
    except Exception as e:
        logging.error(f"WHOIS lookup failed: {e}")
        return {}


def get_my_public_ip():
    """
    Get your current public IP address.
    """
    try:
        response = requests.get("https://api.ipify.org?format=json", timeout=10)
        response.raise_for_status()
        return response.json().get("ip")
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to get public IP: {e}")
        return None


def ip_lookup(ip):
    """
    Perform a full IP lookup and return formatted information.
    """
    try:
        # Get primary data from ip-api.com
        data = get_ip_info(ip)
        if data.get("status") == "fail":
            logging.error(f"API Error: {data.get('message', 'Unknown error')}")
            return None

        info_lines = []
        for key, value in data.items():
            info_lines.append(f"[+] {key}: {value}")

        lat = data.get("lat")
        lon = data.get("lon")

        # Add map links if coordinates are available
        if lat and lon:
            google_maps_link = f"https://www.google.com/maps/@{lat},{lon},15z"
            twogis_link = f"https://2gis.ru/geo/{lon}%2C{lat}?m={lon}%2C{lat}%2F13.74"
            yandex_maps_link = f"https://yandex.ru/maps/?ll={lon},{lat}&z=15"

            info_lines.append(f"[+] Google Maps link: {google_maps_link}")
            info_lines.append(f"[+] 2GIS link: {twogis_link}")
            info_lines.append(f"[+] Yandex Maps link: {yandex_maps_link}")

        # Get additional data from ipinfo.io
        ipinfo_data = get_additional_info(ip)
        if 'error' not in ipinfo_data:
            info_lines.append("\n[+] Additional information from ipinfo.io:")
            for key, value in ipinfo_data.items():
                info_lines.append(f"[+] {key}: {value}")
        else:
            info_lines.append("[!] Could not fetch additional info from ipinfo.io")

        # Ask user for search radius
        radius_input = pystyle.Write.Input(
            "\n[?] Enter search radius in meters (e.g., 100): ",
            pystyle.Colors.red,
            interval=0.005
        )
        try:
            radius = int(radius_input)
        except ValueError:
            logging.warning("Invalid radius format. Using default 100 meters.")
            radius = 100

        # Query Overpass API for nearby objects
        if lat and lon:
            overpass_data = get_nearby_objects(lat, lon, radius)
            if 'elements' in overpass_data:
                nearby_houses = len([elem for elem in overpass_data['elements'] if elem['type'] == 'node'])
                info_lines.append(f"[+] Number of objects within {radius} meters: {nearby_houses}")
            else:
                info_lines.append("[!] Could not retrieve nearby objects.")

        # Get WHOIS info
        whois_info = get_whois_info(ip)
        if whois_info:
            info_lines.append("\n[+] WHOIS information (likely the ISP):")
            for key, value in whois_info.items():
                if value:
                    # Avoid printing overly long WHOIS values
                    if isinstance(value, list):
                        value_str = ', '.join(str(v) for v in value[:3])
                        if len(value) > 3:
                            value_str += "..."
                    else:
                        value_str = str(value)
                    info_lines.append(f"[+] {key}: {value_str}")

        return "\n".join(info_lines)

    except Exception as e:
        logging.error(f"An unexpected error occurred: {str(e)}")
        return None


def show_credits():
    """
    Display credits information.
    """
    credits = """
╔══════════════════════════════════════════╗
║         IP INFORMATION TOOL              ║
╠══════════════════════════════════════════╣
║  Made by: @sockets_soft                  ║
║  Telegram: https://t.me/sockets_soft     ║
║  Version: 1.0                            ║
║  Features:                               ║
║  • IP Geolocation                         ║
║  • Maps Integration                        ║
║  • WHOIS Lookup                            ║
║  • Nearby Objects Search                    ║
║  • Your Public IP                           ║
╚══════════════════════════════════════════╝
    """
    pystyle.Write.Print(credits, pystyle.Colors.red, interval=0.001)


def show_menu():
    """
    Display the main menu.
    """
    menu = """
╔══════════════════════════════════════════╗
║              MAIN MENU                   ║
╠══════════════════════════════════════════╣
║  [1] 📍 Credits                          ║
║  [2] 🔍 IP Lookup                         ║
║  [3] 🖥️  My IP                             ║
║  [4] 🚪 Exit                               ║
╚══════════════════════════════════════════╝
    """
    pystyle.Write.Print(menu, pystyle.Colors.red, interval=0.001)


def main():
    """
    Main function with menu system.
    """
    while True:
        show_menu()
        
        choice = pystyle.Write.Input(
            "\n[?] Select an option (1-4): ",
            pystyle.Colors.red,
            interval=0.005
        )

        if choice == '1':
            # Credits
            show_credits()
            pystyle.Write.Input(
                "\n[!] Press Enter to return to menu...",
                pystyle.Colors.red,
                interval=0.005
            )

        elif choice == '2':
            # IP Lookup
            while True:
                ip = pystyle.Write.Input(
                    "\n[?] Enter IP address to lookup: ",
                    pystyle.Colors.red,
                    interval=0.005
                )

                if not is_valid_ip(ip):
                    pystyle.Write.Print(
                        "[!] Invalid IP address format.\n",
                        pystyle.Colors.red,
                        interval=0.005
                    )
                    continue
                
                result = ip_lookup(ip)
                if result:
                    pystyle.Write.Print(result, pystyle.Colors.red, interval=0.005)

                again = pystyle.Write.Input(
                    "\n[?] Do you want to check another IP? (y/n): ",
                    pystyle.Colors.red,
                    interval=0.005
                )
                if again.lower() != 'y':
                    break

        elif choice == '3':
            # My IP
            pystyle.Write.Print("\n[+] Getting your public IP...\n", pystyle.Colors.red, interval=0.005)
            my_ip = get_my_public_ip()
            
            if my_ip:
                pystyle.Write.Print(f"[+] Your public IP is: {my_ip}", pystyle.Colors.red, interval=0.005)
                
                # Optional: ask if user wants to lookup their own IP
                lookup_own = pystyle.Write.Input(
                    "\n[?] Do you want to lookup information for your IP? (y/n): ",
                    pystyle.Colors.red,
                    interval=0.005
                )
                
                if lookup_own.lower() == 'y':
                    result = ip_lookup(my_ip)
                    if result:
                        pystyle.Write.Print(result, pystyle.Colors.red, interval=0.005)
            else:
                pystyle.Write.Print("[!] Could not retrieve your public IP.", pystyle.Colors.red, interval=0.005)
            
            pystyle.Write.Input(
                "\n[!] Press Enter to return to menu...",
                pystyle.Colors.red,
                interval=0.005
            )

        elif choice == '4':
            # Exit
            pystyle.Write.Print(
                "\n[!] Goodbye! Thanks for using IP Tool by @sockets_soft\n",
                pystyle.Colors.red,
                interval=0.005
            )
            break

        else:
            pystyle.Write.Print(
                "\n[!] Invalid option. Please choose 1-4.\n",
                pystyle.Colors.red,
                interval=0.005
            )
            pystyle.Write.Input(
                "Press Enter to continue...",
                pystyle.Colors.red,
                interval=0.005
            )


if __name__ == "__main__":
    main()
