import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
import json
import html # Knižnica na opravu &quot;

def xray_lidl(url):
    print(f"Skenujem: {url}")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    response = requests.get(url, headers=headers)
    html_content = response.text

    # Hľadané slovo (musí byť presne tak, ako ho vidíš v prehliadači, alebo časť z neho)
    # Skúsime "paradajk", to chytí aj "paradajky", "paradajka" atď.
    search_term = "paradajk"

    index = html_content.find(search_term)

    if index != -1:
        print("\n✅ NAŠIEL SOM TO! Tu je okolie slova:")
        print("-" * 50)

        # Vytiahneme text okolo (context)
        start = max(0, index - 100)
        end = min(len(html_content), index + 100)

        context = html_content[start:end]
        print(context)
        print("-" * 50)
        print("Pošli mi, prosím, tento výpis medzi čiarami.")
    else:
        print("❌ Slovo sa nenašlo (možno je s veľkým P alebo inak skloňované?)")


def scrape_lidl_category(url):
    print(f"🛒 Sťahujem leták: {url}")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    try:
        response = requests.get(url, headers=headers)

        # 1. Odčarovanie HTML entít (&quot; -> ")
        clean_html = html.unescape(response.text)

        # 2. Vytiahnutie zoznamu MIEN
        names_match = re.search(r'"productnames"\s*:\s*\[(.*?)\]', clean_html)

        # 3. Vytiahnutie zoznamu CIEN (amounts)
        amounts_match = re.search(r'"amounts"\s*:\s*\[(.*?)\]', clean_html)

        if names_match and amounts_match:
            # Prevedieme stringy na Python zoznamy
            # Pridáme [] okolo stringu, aby to json.loads pochopil
            names_list = json.loads(f"[{names_match.group(1)}]")
            prices_list = json.loads(f"[{amounts_match.group(1)}]")

            print(f"\nNájdených {len(names_list)} položiek. Filtrujem ceny...\n")

            found_products = []

            # 4. Spárovanie (zip) - prejdeme oba zoznamy naraz
            for name, price in zip(names_list, prices_list):
                # Zaujímajú nás len položky, ktoré majú cenu (nie sú null)
                if price is not None:
                    # Uložíme do zoznamu
                    item = {"name": name, "price": price}
                    found_products.append(item)

                    # Výpis do konzoly
                    print(f"✅ {name:<40} {price} €")

            print(f"\n--- HOTOVO ---")
            print(f"Úspešne získaných {len(found_products)} produktov s cenou.")
            return found_products

        else:
            print("❌ Nepodarilo sa nájsť dátové polia (Lidl zmenil názvy?).")
            return []

    except Exception as e:
        print(f"Chyba: {e}")
        return []

def get_current_offer_urls():
    base_url = "https://www.lidl.sk/"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    print("Krok 1: Skenujem hlavnú stránku a hľadám aktuálne letáky...")

    try:
        response = requests.get(base_url, headers=headers)
        if response.status_code != 200:
            print("Chyba pri načítaní hlavnej stránky")
            return []

        soup = BeautifulSoup(response.text, "lxml")

        # Hľadáme všetky odkazy na stránke
        all_links = soup.find_all("a", href=True)

        found_urls = set()  # Použijeme set, aby sme nemali duplicity

        for link in all_links:
            href = link['href']

            # FILTER: Hľadáme odkazy, ktoré vyzerajú ako kategórie ponúk
            # Lidl má štruktúru: /c/nazov-akcie/a123456...
            if "/c/" in href and "ovocie-a-zelenina" in href:
                # Spojíme relatívnu cestu (napr. /c/akcia) s hlavnou doménou
                full_url = urljoin(base_url, href)
                found_urls.add(full_url)

        return list(found_urls)

    except Exception as e:
        print(f"Chyba: {e}")
        return []

def main():
    # 1. Získame dynamické URL
    offer_urls = get_current_offer_urls()

    if not offer_urls:
        print("Nenašli sa žiadne odkazy na ponuky.")
        return

    print(f"\nNašiel som {len(offer_urls)} aktívnych kategórií:")
    for url in offer_urls:
        print(f" -> {url}")

    # 2. (Tu by sme neskôr vybrali prvú URL a stiahli z nej produkty)
    # vybrana_url = offer_urls[0]
    # scrape_products(vybrana_url)


if __name__ == "__main__":
    # URL (napr. Ovocie a Zelenina)
    TEST_URL = "https://www.lidl.sk/c/ovocie-a-zelenina/a10060883"
    produkty = scrape_lidl_category(TEST_URL)