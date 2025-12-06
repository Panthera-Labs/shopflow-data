import requests
import html
import json
import re
import time
from bs4 import BeautifulSoup
from urllib.parse import urljoin


# --- 1. ČASŤ: ROBOTNÍK (Scraper jednej kategórie) ---
# Toto je ten vyladený kód z minula

def get_json_list(text, key_name):
    """Bezpečné vytiahnutie JSON zoznamu z textu."""
    patterns = [f'"{key_name}":[', f'"{key_name}" : [', f'"{key_name}": [']
    start_idx = -1
    for p in patterns:
        start_idx = text.find(p)
        if start_idx != -1: break

    if start_idx == -1: return None
    array_start = text.find('[', start_idx)
    if array_start == -1: return None

    bracket_count = 0
    json_str = ""
    for i in range(array_start, len(text)):
        char = text[i]
        json_str += char
        if char == '[':
            bracket_count += 1
        elif char == ']':
            bracket_count -= 1
        if bracket_count == 0: break

    try:
        return json.loads(json_str)
    except:
        return None


def fallback_price_search(html_text, product_name):
    """Hľadanie ceny v texte, ak zlyhá JSON."""
    start_pos = html_text.find(product_name)
    if start_pos == -1: return None
    chunk = html_text[start_pos: start_pos + 1500]
    match = re.search(r'[>:"\s](\d+\.\d{2})[<,"}]', chunk)
    if match: return float(match.group(1))
    return None


def scrape_category_items(url):
    print(f"   ⛏️ Ťažím produkty z: {url}")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        clean_html = html.unescape(response.text)

        names = get_json_list(clean_html, "productnames")
        amounts = get_json_list(clean_html, "amounts")
        lidlplus = get_json_list(clean_html, "lidlPlus")

        if not names:
            return []

        max_len = len(names)
        if not amounts: amounts = [None] * max_len
        if not lidlplus: lidlplus = [None] * max_len

        products = []
        for i in range(max_len):
            name = names[i]
            if not name or len(name) < 2: continue

            price = None

            # Priorita 1: Bežná cena
            if i < len(amounts) and amounts[i] is not None:
                price = amounts[i]
            # Priorita 2: Lidl Plus
            elif i < len(lidlplus) and lidlplus[i] is not None:
                try:
                    lp_data = lidlplus[i]
                    if isinstance(lp_data, list) and lp_data:
                        price = lp_data[0].get('price', {}).get('price')
                    elif isinstance(lp_data, dict):
                        price = lp_data.get('price', {}).get('price')
                except:
                    pass

            # Priorita 3: Fallback
            if price is None:
                price = fallback_price_search(clean_html, name)

            if price:
                products.append({"name": name, "price": price})

        return products

    except Exception as e:
        print(f"   ⚠️ Chyba pri scrapovaní kategórie: {e}")
        return []


# --- 2. ČASŤ: MANAŽÉR (Hľadanie kategórií) ---

def find_all_categories():
    base_url = "https://www.lidl.sk/"
    print(f"🔍 Skenujem hlavnú stránku: {base_url} ...")

    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = requests.get(base_url, headers=headers)
        soup = BeautifulSoup(response.text, "lxml")

        # Hľadáme všetky odkazy
        links = soup.find_all("a", href=True)

        category_urls = set()

        for link in links:
            href = link['href']
            full_url = urljoin(base_url, href)

            # --- FILTROVACIA LOGIKA ---
            # 1. Musí to byť podstránka /c/ (Category)
            # 2. Musí obsahovať ID na konci (písmeno 'a' nasledované číslami), napr. a10060883
            # 3. Vynecháme recepty, kariéru a právne veci
            if "/c/" in full_url and re.search(r'/a\d+$', full_url):
                if "recepty" not in full_url and "kariera" not in full_url:
                    category_urls.add(full_url)

        sorted_urls = sorted(list(category_urls))
        print(f"🎯 Našiel som {len(sorted_urls)} unikátnych kategórií.")
        return sorted_urls

    except Exception as e:
        print(f"❌ Chyba pri hľadaní kategórií: {e}")
        return []


# --- 3. ČASŤ: HLAVNÝ PROGRAM ---

def main():
    print("=== LIDL SCRAPER V1.0 ===")

    # 1. Získaj zoznam URL
    urls = find_all_categories()

    if not urls:
        print("Koniec: Žiadne kategórie.")
        return

    all_database = {}  # Tu budeme ukladať výsledky: { "URL_kategorie": [produkty...] }
    total_products = 0

    # 2. Prechádzaj každú URL
    for index, url in enumerate(urls):
        print(f"\n[{index + 1}/{len(urls)}] Spracovávam kategóriu...")

        # Získame názov kategórie z URL pre krajší výpis (napr. "ovocie-a-zelenina")
        cat_name = url.split("/c/")[-1].split("/")[0]

        items = scrape_category_items(url)

        if items:
            print(f"   ✅ Nájdených {len(items)} produktov.")
            all_database[cat_name] = items
            total_products += len(items)
        else:
            print("   ❌ Žiadne produkty (asi prázdna alebo iný typ stránky).")

        # Slušnosť voči serveru - počkáme 1 sekundu
        time.sleep(1)

    # 3. Uložíme výsledok
    print(f"\n==========================================")
    print(f"HOTOVO! Stiahnutých spolu {total_products} produktov.")

    output_filename = "lidl_data.json"
    with open(output_filename, "w", encoding="utf-8") as f:
        json.dump(all_database, f, ensure_ascii=False, indent=4)

    print(f"Dáta uložené do súboru: {output_filename}")


if __name__ == "__main__":
    main()