# Hypoxia & HRV Studio állapotfelmérés

## V0.9.2 – Launcher v1.0, 2026-12-14

A korábbi környezetátalakításkor 13 Windows-parancsindító újragenerálása után a RECORD még az előző példányok lenyomatait tartalmazta. Az előző .venv megfelelő fájljai egyeztek ezekkel. Az indítókód és a beágyazott Python-program egyezett, az új értelmezőútvonal a .venv-dev környezethez tartozott. A javítás előtti eltérések csomagonkénti száma fonttools 4, mutagen 6, numpy 2, plotly 1.

A javítás csak a fonttools 4.69.1, mutagen 1.48.1, numpy 2.5.5 és plotly 7.2.0 csomagot érintette. Mindegyik kompatibilis wheel közvetlenül a hivatalos PyPI kiadási adatai alapján érkezett. A letöltési méretet és az SHA-256 lenyomatot egyeztettük. A korábbi cache-t nem használtuk. A négy csomag 2968 fájljánál nem volt hard link vagy átfedés a többi rögzített csomaggal. Ellenőrzött mentés és jelzőérvénytelenítés után a .venv-dev saját pipje csak a négy helyi wheelt telepítette újra, függőségfeloldás nélkül. A RECORD állományokat a pip állította elő.

A Gitből kizárt .launcher-rollback-v092 mappában a packages.zip a négy csomag eredeti fájljait őrzi .venv-dev gyökérhez viszonyítva. A manifest.json tartalmazza az archívum, az eredeti fájlok és a letöltések SHA-256 értékeit. A régi jelző érvénytelenítve marad. Visszaállítás csak külön döntés után, leállított alkalmazással, az archívum ellenőrzésével és az új fájllista összevetésével történhet. Csak az érintett csomagok eredeti fájljait állítsd vissza, tartalmi ellenőrzéssel. A régi állapotban a 13 eltérés újra jelentkezne. A készjelzőt ne állítsd vissza, a teljes ellenőrzés kötelező.

Mind a 27 verzió, a négy javított RECORD, a 13 indító, a 28 modulimport és a pip check megfelelt. A d404e6a három változatlan Launcher-fájlja a .venv-dev környezetet használja. A 27 rögzített csomag mellett csak pip 25.0.1 engedélyezett. A 27 saját RECORD sor nem tartalmazott lenyomatot. Az eredeti indító és ellenőrző megmaradt, az archivált BAT a korábbi ellenőrző új fájlnevére hivatkozik.

Egyszeri mérések elkülönített szintetikus módban. A --full 24 339 ms, --check 1218 ms, meglévő környezetes SETUP 4149 ms, látható GUI 5361 ms volt. A normál indítás saját bezárási rutinja sikeres volt. A hibás, hiányzó és kifelé mutató konfigurációt a tárolómodul ideiglenes másolatán próbáltuk, mindhárom helyi alapértékre váltott. A tényleges konfiguráció célútvonalai a kijelölt teszttáron belül maradtak.

A test_studio.py szimulált BLE-adatfolyama, a SpO2- és pulzuskijelzés, a szintetikus hipoxiaidő, a gyorsított baseline, a munkamenet, CSV-visszajátszás, HTML, napi, 7 és 30 napos összesítés, néma MP3 és metronóm megfelelt. Külön szintetikus értéksorral ellenőriztük a koherenciaidő számlálását. A tesztvédelmet az asyncio helyi jelzőkapcsolatához igazítottuk. A felhasználó megerősítette a V0.9.2 sikeres kézi indítását. Valós eszközpróbát és visszaállítási próbát nem végeztünk.

## Korábbi állapotfelmérés


2026-12-13 | Development | A felület és a projekt verziójelölése V0.9.2. A README fejlécét egységesítettük.

## Felépítés és működés

- A gyökérben hat Python-modul, START.bat, requirements.txt és README.txt volt. Az alkönyvtárak a .venv és a __pycache__. Tesztcsomag és Git-tár nem volt.
- studio.py kezeli a Tkinter felületet, az élő grafikonokat, a munkameneteket, az eseményeket, a leállításkori CSV-mentést és a CSV-visszajátszást. Az engine.py PPG-ből számít pulzusvariabilitást (PRV), többek között RMSSD-t, valamint jelminőséget és koherenciát. A felület követi a SpO2-t, a pulzust és a küszöb alatt töltött időt.
- A Bleak háttérszálon 10 másodpercig keres, majd az első Airvana, Berry, BM1300 vagy BM1000 névrészletű találathoz kapcsolódik. Több találat esetén téves eszközt választhat. Rögzített GATT-karakterisztikáról érkeznek értesítések időbélyeggel, soron át az ingest és Decoder.feed felé. A karakterisztika UUID nem egyedi készülékcím. Nincs automatikus újracsatlakozás.
- A dekóder 6 és 16 bájtos kereteket pufferel, figyeli a sorszámot és a kieséseket. A keret lezárásához a következő kezdőbájt is kell. Szintetikus bájtfolyammal önállóan vizsgálható. A teljes kapcsolat tesztjéhez helyettesíthető a BleakScanner és a BleakClient, beleértve az értesítési visszahívást és a bontást.
- A légzésvezető ütem- és fázishangokat generál, rezonanciateszt is van. Beszédfelismerést nem találtam. A pygame mixer kezeli az MP3-lejátszást, szünetet, folytatást, tekerést, ismétlést és hangerőt. A Mutagen méri a hosszt. A mixer és a hosszlekérés hibája csendben maradhat. A hang mellé .markers.json kerülhet.
- Ötperces, minőségellenőrzött baseline, időbélyeges CSV és JSON, aktív personal_baseline.json, grafikus előzmények és korábbi referencia kiválasztása működik a kód szerint. A report.py beágyazott Plotly HTML-t készít. A reporting.py CSV-kből összesít, gyorsítótáraz, megnyit és újragenerál. Az archívum fix 90-es küszöbe eltérhet az élő beállítástól.

## Elkülönítés és adatvédelem

A storage.py a GUI és a baseline betöltése előtt választ tárhelyet. A Development kizárólag a .test-data alatt dolgozik. Az alapmappa measurements, a referencia helye Baseline. Hibás vagy hiányzó konfigurációnál helyi alapérték érvényes, veszélyes hivatkozásnál az indítás leáll. A mappaválasztás a munkamenetre szól. A hangjelölők a helyi teszthang mellé kerülnek. A naplóban csak a hangfájl neve szerepel.

A kizárt config.local.json őrzi az eredeti két útvonalat. A config.example.json üres Stable mezőket tartalmaz. Csak Stable nevű telepítési mappában aktívak a külön megadott abszolút útvonalak. Későbbi kiadáskor a helyi konfigurációt külön kell biztosítani. A Stable példányt nem ellenőriztük és nem módosítottuk.

A CSV eseményeket és nyers BLE-adatot, a JSON referenciaértékeket vagy riportindexet, a HTML adatokat és beágyazott Plotly kódot tárol. Ezek és minden helyi média kizártak. A mérések és riportok gyarapodhatnak, azonos fájlnév felülírást okozhat. Az archív HTML ideiglenes fájlja finally ágban törlődik. A baseline atomikus cseréje hiba esetén .tmp fájlt hagyhat.

## Python és indítás

A .venv-dev helyi 64 bites Python 3.12.10 környezet a telepített alapértelmezőre épül, globális csomagok nélkül. A 27 rögzített csomag a korábbi környezetből helyben került át, új parancsindítókkal. A régi .venv változatlan visszaállítási tartalék. Szükség esetén a régi értelmezővel közvetlenül futtatható a studio.py. A környezeteket ne másold másik gépre.

A korábbi indítást a START_legacy.bat és a verify_env_legacy.py őrzi. Az új profil beállításait a README.txt tartalmazza.

A korábbi ellenőrző az újragenerált indítókat kihagyta. A Launcher v1.0 a környezeten belüli, lenyomattal rendelkező indítókat is ellenőrzi.

Az elkülönített hibatesztben a hiányzó metaadat, hibás verzió, hiányzó modul és szintaktikailag sérült Mutagen egyaránt leállította az indítást. Tiszta Python 3.12.10 környezetben a PyPI-ról újratelepített 27 csomaggal is sikerült a teljes ellenőrzés és a szintetikus tesztsor.

## Ellenőrzés és Git

A .venv-dev\Scripts\python.exe -E -s -B test_studio.py helyi FFmpeg programot igényel. Rejtett Tk felületen, ideiglenes szintetikus fájlokkal és néma SDL kimenettel fut. A BLE-keresést és klienst helyettesíti. Sikeres volt az értesítés, adatfeldolgozás és kijelzés, a gyorsított ötperces baseline, a munkamenet, a CSV-visszajátszás, HTML, napi, heti és 30 napos összesítés, a metronóm, a légzésvezető, az MP3 és a bezárás. A grafikus megjelenés és a valódi hardver nem volt tesztelve. Az engine.py, report.py és reporting.py ellenőrzőösszege változatlan.

A helyi Git ág main. A .gitignore név szerint engedélyezi a megosztható fájlokat. A .gitattributes a BAT munkapéldányban CRLF, a többi szövegnél LF sorvéget ír elő. Az eredeti környezet 372,90 MB, az új 286,91 MB. A teszt ideiglenes adatai kilépéskor törlődnek.
