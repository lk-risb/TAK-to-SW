# TAK-to-SW

Sujungia TAK Server ir SitaWare HQ. Viena programa abiem kryptimis, veikia Linux, Windows ir macOS.

Angliškai: [README.md](README.md)

| TAK | SitaWare |
|---|---|
| žymeklis, piešinys | NVG srauto objektas (SitaWare jį pasiima pati) |
| TAK naudotojas | pajėgų sekimo takelis per NFFI arba FFI |
| žymeklis, piešinys | sluoksnio, kurį SitaWare eksportuoja kaip NVG, objektas |

Niekas negrįžta į sistemą, iš kurios atėjo. Ką ištrina objekto sistema, dingsta ir kitoje pusėje. Tuo metu programa turi veikti:
jai neveikiant ištrintas TAK žymeklis SitaWare sistemoje lieka iki paros, o ištrintas SitaWare objektas lieka TAK sistemoje, kol jį ištrina TAK naudotojas.

Duomenis verčia [transformer](https://github.com/lk-risb/transformer), git submodule'is. Išbandyta su tikrais TAK Server ir SitaWare HQ: žymeklis pasiekė NVG srautą, o TAK naudotojas SitaWare sistemoje atsirado kaip savas vienetas (FFI). Su jais dar neišbandyta: kaip SitaWare pasiima NVG srautą, NFFI ir kelias iš SitaWare į TAK.

## Diegimas

Reikia git ir Python 3.11 arba naujesnio. Windows sistemoje vietoj `python3` rašykite `py`.

```sh
git clone https://github.com/lk-risb/TAK-to-SW.git
cd TAK-to-SW
python3 tak_to_sw.py install
```

Atnaujinimas: `git pull`, tada dar kartą paskutinė komanda.

## Nustatymai

1. Nukopijuokite `settings.env.example` į `settings.env`.
2. TAK Server: sukurkite šiai programai kliento sertifikatą. Reikalingus failus iš `.p12` padaro šios komandos:

   ```sh
   mkdir certs
   openssl pkcs12 -legacy -in client.p12 -clcerts -nokeys -out certs/client.pem
   openssl pkcs12 -legacy -in client.p12 -nocerts -nodes -out certs/client.key
   openssl pkcs12 -legacy -in truststore.p12 -nokeys -out certs/ca.pem
   ```

3. SitaWare, žymekliai ir piešiniai: pridėkite NVG Import Subscription su adresu `https://<šis kompiuteris>:8088/nvg` ir nustatymuose įrašytu naudotoju bei slaptažodžiu.
4. SitaWare, TAK naudotojai: NFFI ir FFI valdymo lange pridėkite IP1 Client. Jo port'ą įrašykite į `SITAWARE_FORCE_CONNECT`.
5. Iš SitaWare į TAK: sluoksnius, kuriuos turi matyti TAK naudotojai, eksportuokite kaip NVG 2.0. Eksporto adresą įrašykite į failą, kurį gali skaityti tik šios programos naudotojas.
   Neeksportuokite sluoksnio su pajėgų sekimo takeliais: kiekvienas TAK naudotojas grįžtų į TAK kaip antras žymeklis.

Be 4 ar 5 žingsnio ta dalis išjungta. NFFI ir FFI neturi nei prisijungimo, nei šifravimo: naudokite VPN.

## Paleidimas

```sh
.venv/bin/python tak_to_sw.py
```

Windows: `.venv\Scripts\python tak_to_sw.py`.

Kaip Linux tarnyba, root teisėmis, kai katalogas su nustatymais yra `/opt/TAK-to-SW`:

```sh
cd /opt/TAK-to-SW
useradd --system --home-dir /opt/TAK-to-SW --shell /usr/sbin/nologin tak-to-sw
install -d -o tak-to-sw -g tak-to-sw -m 700 state
chgrp -R tak-to-sw settings.env certs
chmod -R u=rwX,g=rX,o= settings.env certs
cp tak-to-sw.service /etc/systemd/system/
systemctl enable --now tak-to-sw
```

`curl -u <naudotojas> http://127.0.0.1:8088/healthz` rodo, kiek objektų yra sraute ir kada SitaWare paskutinį kartą jį pasiėmė.

## Testai

```sh
.venv/bin/python -m pip install pytest
.venv/bin/python -m pytest tests
```

Licencija: [EUPL-1.2](LICENSE)
