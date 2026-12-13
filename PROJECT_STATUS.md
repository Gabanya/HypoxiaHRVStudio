# Hypoxia & HRV Studio állapotfelmérés

2026-12-13 | Development | A felület verziója V0.9.2, a projekt megnevezése V0.92. A README fejlécét egységesítettük.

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

A START.bat --check offline ellenőrzi mind a 27 verziót, a modulok importját és helyét. A normál indítás az ellenőrzött folyamatot használja tovább. A verify_env.py a requirements.txt SHA-256 lenyomatát tárolja, változáskor pip check is fut. Hiba esetén az indítás megáll. A kézi javítás menetét a README.txt ismerteti.

A START.bat --full a pip check mellett a site-packages könyvtárban lévő, RECORD lenyomattal ellátott csomagfájlokat is ellenőrzi. Az újragenerált parancsindítókat és a lenyomat nélküli fájlokat kihagyja. A helyi RECORD nem külső hitelesítési forrás.

Az elkülönített hibatesztben a hiányzó metaadat, hibás verzió, hiányzó modul és szintaktikailag sérült Mutagen egyaránt leállította az indítást. Tiszta Python 3.12.10 környezetben a PyPI-ról újratelepített 27 csomaggal is sikerült a teljes ellenőrzés és a szintetikus tesztsor.

## Ellenőrzés és Git

A .venv-dev\Scripts\python.exe -E -s -B test_studio.py helyi FFmpeg programot igényel. Rejtett Tk felületen, ideiglenes szintetikus fájlokkal és néma SDL kimenettel fut. A BLE-keresést és klienst helyettesíti. Sikeres volt az értesítés, adatfeldolgozás és kijelzés, a gyorsított ötperces baseline, a munkamenet, a CSV-visszajátszás, HTML, napi, heti és 30 napos összesítés, a metronóm, a légzésvezető, az MP3 és a bezárás. A grafikus megjelenés és a valódi hardver nem volt tesztelve. Az engine.py, report.py és reporting.py ellenőrzőösszege változatlan.

A helyi Git ág main. A .gitignore név szerint engedélyezi a megosztható fájlokat. A .gitattributes a BAT munkapéldányban CRLF, a többi szövegnél LF sorvéget ír elő. Az eredeti környezet 372,90 MB, az új 286,91 MB. A teszt ideiglenes adatai kilépéskor törlődnek.
