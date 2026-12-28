import re, sys, subprocess, urllib.request, html
def baslik_temizle(r):
 t=html.unescape(re.sub(r"\s+"," ",r)).strip()
 t=re.sub(r"\s*:\s*[^:]*Amazon\.com\.tr.*$","",t,flags=re.I)
 t=re.sub(r"\s*:\s*(Moda|Ayakkab\u0131|Giyim|Elektronik).*$","",t,flags=re.I)
 t=re.sub(r"\s*-\s*D\u00fc\u015f\u00fck Taban.*$","",t,flags=re.I)
 return (t[:45].rsplit(" ",1)[0] if len(t)>45 else t).strip(" :-,")

def urun_ekle(url, kat=None):
    asin_m = re.search(r'/dp/([A-Z0-9]{10})', url)
    if not asin_m:
        print("HATA: ASIN kodu bulunamadi!")
        return
    asin = asin_m.group(1)
    aff_url = url if "tag=nexorin-21" in url else f"https://www.amazon.com.tr/dp/{asin}?tag=nexorin-21"

    req = urllib.request.Request(
        f"https://www.amazon.com.tr/dp/{asin}",
        headers={
            "User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
            "Accept-Language": "tr-TR,tr;q=0.9"
        }
    )
    try:
        page = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="ignore")
    except Exception as e:
        print("Sayfa cekilemedi:", e)
        return

    # Baslik
    t_m = re.search(r'id="productTitle"[^>]*>\s*(.*?)\s*</span>', page, re.S) or re.search(r'<title>(.*?)</title>', page, re.S)
    title = baslik_temizle(t_m.group(1)) if t_m else f"Amazon Urun {asin}"

    # Fiyat
    pw = re.search(r'class="a-price-whole">([\d\.]+)', page)
    pf = re.search(r'class="a-price-fraction">(\d+)', page)
    price = f"₺{pw.group(1)},{pf.group(1) if pf else '00'}" if pw else "Fiyatı Gör"

    # Gorsel
    img_m = re.search(r'"hiRes":"(https://m\.media-amazon\.com/images/I/[^"]+)"', page) or \
            re.search(r'"large":"(https://m\.media-amazon\.com/images/I/[^"]+)"', page) or \
            re.search(r'property="og:image"\s+content="([^"]+)"', page)
    img = img_m.group(1) if img_m else ""

    if not img:
        print("UYARI: Gorsel cekilemedi (Amazon bot korumasina takilmis olabilir).")
        return

    # Kategori tahmini
    if not kat:
        low = title.lower()
        if any(k in low for k in ["ayakkabı", "ayakkabi", "sneaker", "bot", "terlik"]):
            kat = "ayakkabi"
        elif any(k in low for k in ["çocuk", "cocuk", "kız", "erkek çocuk", "bebek"]):
            kat = "cocuk"
        else:
            kat = "giyim"

    card = f'''
<div class="tr-card" data-cat="{kat}">
  <img src="{img}" alt="{title}">
  <h3>{title}</h3>
  <div class="tr-action"><span class="tr-price">{price}</span><a href="{aff_url}" target="_blank" rel="nofollow sponsored" class="btn-tr">Fırsatı Gör →</a></div>
</div>
'''
    s = open("index.html", encoding="utf-8").read()
    hedef = '<div class="tr-card" data-cat="cocuk">'
    if hedef not in s:
        print("HATA: index.html icinde hedef yer bulunamadi!")
        return
    if asin in s:
        print(f"ATLANDI: {title} ({asin}) zaten sitede var.")
        return

    s = s.replace(hedef, card + hedef, 1)
    open("index.html", "w", encoding="utf-8").write(s)
    print(f"EKLENDI [{kat}]: {title} | {price}")
    subprocess.run(["git", "add", "index.html"])
    subprocess.run(["git", "commit", "-m", f"Auto add {asin}"])
    subprocess.run(["git", "push"])

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanim: python3 ekle.py <amazon_link> [giyim|ayakkabi|cocuk]")
    else:
        urun_ekle(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
