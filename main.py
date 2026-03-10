from dataclasses import dataclass
from http import client
import re
import sqlite3 as sql
import chardet
import httpx
import asyncio
from bs4 import BeautifulSoup
from itertools import batched

PROG_URL = 'https://www.progarchives.com/'
headers = {
'Host': 'www.progarchives.com',
'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:148.0) Gecko/20100101 Firefox/148.0',
'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
'Accept-Language': 'en-US,en;q=0.9',
'Accept-Encoding': 'utf-8',
'Alt-Used': 'www.progarchives.com',
'Connection': 'keep-alive',
'Referer': 'https://www.progarchives.com/bands-alpha.asp',
'Cookie': 'cf_clearance=dZuRVPh.yYiS.JTWcrTIxRrgmgK6I92OCVOEC1t36hQ-1772764012-1.2.1.1-1d9JoEjSbxXIC1YLVXYhyoxlZbM97L.Kt7CFk.9iwVsjxG.T4dbpXzAjW9G.O.r6gbeT9torvIxOP49PvwD_RL.am0uOavFfY9vHNV0udBQSpNnWfBz4OGvg59xrJu_tDeVqrC67WAy02QQtWQ6gS51nFArbopuuneQ7sIjv9CjQ822qKi11LM8_XlRmYyCNCJLIU9gaRZ9f1SfedWTUUICkpmalQcex6xmpReBPFArg7LDCeIhaYzdryoTtLWGG; ASPSESSIONIDASDQDQDS=OLBODACBKBBKHHKFMCNLJNNE; ASPSESSIONIDCCBRBBAD=FJEOIMOCFNAJDKDIODDMPJDK; ASPSESSIONIDQACCQQCD=GNICIMABNEHONGCPPBAGLAKN; wwf11lVisit=LV=2026%2D03%2D05+18%3A29%3A31; wwf11sID=SID=2120049b57e15a8889d42694dfc6c7704976852; ASPSESSIONIDSCDDQRDC=CDMADILAJKAOHNAJHHJFOLHG',
'Upgrade-Insecure-Requests': '1',
'Sec-Fetch-Dest': 'document',
'Sec-Fetch-Mode': 'navigate',
'Sec-Fetch-Site': 'same-origin',
'Sec-Fetch-User': '?1',
'Priority': 'u=0, i'}
def autodetect(content):
    print(chardet.detect(content).get("encoding"))
    return chardet.detect(content).get("encoding")

@dataclass
class Band:
    name: str
    url: str
    id: int

async def bands_letter(start_letter):
    '''Returns a list of bands starting with the given letter'''
    url = PROG_URL + f"bands-alpha.asp?letter={start_letter}"
    async with httpx.AsyncClient() as client:
        # headers = {'X-Custom': 'value'}
        resp = await client.get(url,headers=headers)
    soup = BeautifulSoup(resp.text.encode('utf-8'),'html.parser')
    bands_grid = soup\
                .find("div", {"class": "grid-container"})\
                .find_all("a")
    
    bands = []
    for b in bands_grid:
        url_prefix = PROG_URL + b.get('href')
        name = b.text
        id= re.search(r'\d+', b.get('href')).group()
        bands.append(Band(name, url_prefix, int(id)))
                
    return bands



async def bands_alphabet():
    alphabet = [chr(c) for c in range(65,66+25)]

    # for chunks in batched(alphabet, 10):
    contents = await asyncio.gather(*[bands_letter(l) for l in alphabet[4:5]])
    for bands in contents:
        with sql.connect("progarchives.db") as conn:
            cursor = conn.cursor()
            for band in bands:
                cursor.execute('''INSERT OR IGNORE INTO bands (id, name, url) VALUES (?, ?, ?)''', (band.id, band.name, band.url))
    return [ band for bands in contents for band in bands]     
        
async def parse_band(band_url):
    async with httpx.AsyncClient() as client:
        resp = await client.get(band_url,headers=headers)
        soup = BeautifulSoup(resp.text.encode('utf-8'),'html.parser')
        soup_band_info = soup.find("div", {"id": "main"})
        band_name = soup_band_info.find("h1").text.strip()
        band_genre = soup_band_info\
                .find("h2")\
                .text\
                .strip()\
                .split("•")[0].strip()
        band_country = soup_band_info\
                .find("h2")\
                .text\
                .strip()\
                .split("•")[-1].strip()
        img_url = PROG_URL + soup_band_info.find("img").get("src")
        bio = soup_band_info.find("div", {"id": "artist-biography"}).text.strip()
        discography = soup_band_info.find_all('table')
        discography = map(lambda x:x.find_all('td'),discography)
        print( *discography)
        print(f"Band name: {band_name}, Genre: {band_genre},country: {band_country} img_url: {img_url} , bio: {bio}")
        return 

if __name__ == "__main__":
    with sql.connect("progarchives.db") as conn:
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS bands
                        (id INTEGER PRIMARY KEY, name TEXT, url TEXT)''')
    bands = asyncio.run(bands_alphabet())

    asyncio.run( parse_band(bands[3].url))
    # print(bands)
