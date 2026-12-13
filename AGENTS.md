# HypoxiaHRVStudio – fejlesztési szabályzat

Szabályzatverzió 1.0 • Aktualizálva 2026-12-13 • Hatókör a projekt saját Development könyvtára. A szabályzat verziója független az alkalmazás verziójától.

## A. Általános fejlesztési és biztonsági szabályok

- F01 Kizárólag a felhasználó által meghatározott feladaton dolgozz.
- F02 Magyarul kommunikálj.
- F03 Ne fejlessz önállóan új funkciókat.
- F04 A működő funkciókat és a kezelőfelületet külön kérés nélkül ne módosítsd.
- F05 Ne végezz szükségtelen optimalizálást vagy kódátszervezést.
- F06 Csak az aktuális Development könyvtárban végezz módosításokat.
- F07 A Stable könyvtárhoz, az eredeti alkalmazáskönyvtárhoz és más projektekhez ne nyúlj.
- F08 Ne telepíts rendszerszintű alkalmazásokat külön jóváhagyás nélkül.
- F09 Ne módosíts operációs rendszerbeállításokat.
- F10 Ne törölj felhasználói adatokat.
- F11 Ne tölts fel API-kulcsokat, jelszavakat, személyes adatokat vagy felhasználói médiafájlokat a GitHubra.
- F12 GitHubra csak kifejezett felhasználói jóváhagyással tölts fel.
- F13 Ne hozz létre commitot külön kérés nélkül.
- F14 Ne változtasd meg automatikusan a program verziószámát.
- F15 A feladat végén végezz célzott ellenőrzést.
- F16 Ha három javítási próbálkozás után sem sikerül megoldani egy hibát, állj meg és számolj be róla.
- F17 A további fejlesztési lehetőségeket csak javaslatként jelezd.
- F18 A feladat elvégzése után foglald össze a módosításokat, majd állj le.
- F19 Törekedj a hatékony tokenfelhasználásra, kerüld a szükségtelen fájlbeolvasásokat és ismétlődő teszteléseket.
- F20 Tartsd naprakészen a projekt dokumentációját a jóváhagyott módosítások alapján.

### Hatáskör és leállás

Minden változtatás előtt javasold a célt, fájlkört és ellenőrzést. Közös erőforrás, például megosztott modell, könyvtár vagy gyorsítótár módosításához külön, az erőforrásra szóló engedély kell. Ne módosíts globális Python- vagy Git-beállítást, rendszerkörnyezetet vagy globális csomagokat.

Sikertelen biztonsági vagy véglegesítési ellenőrzéskor azonnal állj le. Jelentsd a hibát, a befejezetlen lépéseket és a biztonságos folytatás feltételeit. Ne próbálkozz újra önállóan. F16 csak szokásos fejlesztési hibára érvényes. Kötelező ellenőrzés hiányában a kiadás nem hagyható jóvá.

Láthatóan hiányos vagy félbeszakadt felhasználói utasításnál azonnal állj meg, kérd a folytatást, és ne következtess a hiányzó részekre. A már egyértelműen jóváhagyott művelethez változatlan hatókörben ne kérj ismét engedélyt. A technikai jogosultságkezelést ne kerüld meg.

A gyors offline környezetellenőrzés során a projekt saját Python-értelmezőjével ténylegesen importáld a kritikus modulokat, és ellenőrizd a betöltési helyüket. Közös Python-csomagtárolás és az uv használata külön jóváhagyással lehetséges. Tartsd logikailag elkülönítve az alkalmazások környezetét és függőségeit. Hard linkkel megosztott csomagfájlt közvetlenül ne szerkessz.

Tárhelyoptimalizáláskor külön jelentsd a logikai fájlméretet és a ténylegesen lefoglalt fizikai tárhelyet. A közös fájlobjektumokat fizikai összesítéskor csak egyszer számold. A nem mért értéket jelöld ismeretlennek.

### Git és adatvédelem

Már a helyi Git-indexből és előzményekből is zárd ki a bizalmas adatokat, személyes útvonalakat, kulcsokat, jelszavakat, sütiket, felhasználói médiát és méréseket. Kijelölés előtt ellenőrizd a .gitignore szabályait és a fájlok tartalmát. A kizárás nem hat a már követett fájlokra. Találatkor állj le, értékek megjelenítése nélkül jelezz, és ne írj át előzményt.

- Ellenőrizd a tároló gyökerét, az ágat és a meglévő munkát az engedélyezett körben. Inicializálás, commit, címke és feltöltés külön döntés. Ne írd felül a felhasználó módosításait vagy az előzményeket.
- Csak név szerint ellenőrzött fájlokat jelölj ki. Zárd ki a környezeteket, titkokat, helyi konfigurációt, naplókat, adatokat, médiát, modelleket, exportokat és mentéseket. Mintakonfiguráció csak üres vagy fiktív értékkel követhető. Rögzítsd a szükséges sorvégeket.
- Kijelölés előtt ellenőrizd a kizárásokat és a már követett fájlokat, commit előtt a kijelölt különbséget, publikálás előtt a küldendő előzményeket, jogokat, célhelyet és ágat. Titkot ne másolj jelentésbe. Kockázat vagy hiányzó vizsgálati engedély esetén állj meg.

## B. Technikai, tesztelési és tárhelygazdálkodási szabályok

### Python és függőségek

Rögzítsd a tesztelt Python-verziót és architektúrát, valamint célplatformonként minden közvetlen és közvetett függőség pontos verzióját (csomag==verzió). A gyors ellenőrzés csak a jóváhagyott verziókkal és sikeres részletes ellenőrzéssel megalapozott környezetet fogadhatja el. Jóváhagyás nélkül tilos az újratelepítés is.

- A projekt saját virtuális környezetének közvetlen értelmezőjét használd. Ellenőrizd a verziót, architektúrát és elkülönítést. Ne másolj környezetet gépek között. Új környezet, telepítés, frissítés vagy hálózati hozzáférés előtt kérj külön engedélyt. Ne indíts automatikusan telepítő indítót.
- Gyors ellenőrzés engedélyezett indítás előtt, offline. Vesd össze a követelményfájl SHA-256 lenyomatát az utolsó sikeres ellenőrzéssel, a telepített verziókat a rögzített verziókkal, majd tényleges importtal ellenőrizd a kritikus modulok betölthetőségét és helyét. Egyező lenyomat önmagában kevés.
- Részletes ellenőrzés kiadás előtt, környezetváltozáskor, hiányzó vagy eltérő jelzőnél és hiba esetén. Vizsgáld a teljes függőségi láncot a helyi python -m pip check paranccsal, a verziókat és az engedélyezett, elkülönített importpróbákat. Ha elérhető, ellenőrizd a RECORD fájllenyomatokat. Jelentsd a kihagyott fájlokat. A helyi lenyomat nem hitelesíti az eredetet.
- Hiba esetén állj meg automatikus javítás nélkül. Jelzőt csak engedélyezett íráskor, sikeres részletes vizsgálat és változatlan követelmények mellett frissíts. Dokumentáld a tesztelt verziókat és a külső eszközöket.

Hibás környezetben az alkalmazás ne induljon el. Az üzenet nevezze meg az ellenőrzési lépést, a hibás komponenst, az elvárt és tapasztalt állapotot, valamint a javasolt javítást. Titkot és személyes útvonalat ne írj ki.

### Tesztjegyzőkönyv

Az érintett funkciókat elkülönítve, szintetikus bemenettel ellenőrizd. Külön sorold fel a sikeres, sikertelen, félbeszakadt és el nem végzett próbákat. Add meg a környezetet, az elvárt és tényleges eredményt, kihagyáskor az okot és a fennmaradó kockázatot. A szimulációt, a korábbi dokumentált eredményt és a most elvégzett valós próbát külön jelöld.

### Tárhely és ideiglenes fájlok

- T01 Fejlesztés és teszt után ellenőrizd a saját munkafájlokat. Újabb jóváhagyás nélkül csak az aktuális jóváhagyott feladatban saját magad által létrehozott, egyértelműen azonosított, szükségtelenné vált ideiglenes tesztfájlt távolíthatod el biztonságosan, az útvonal és a tulajdon ellenőrzése után. Korábbi, ismeretlen vagy felhasználói fájlhoz külön engedély kell. A védett adatok törlési tilalma érvényben marad.
- T02 Ha az alkalmazás ideiglenes fájlt ír, használjon elkülönített, munkamenetenként egyedi munkakönyvtárat.
- T03 Szabályos kilépéskor törölje a saját munkamenetéhez tartozó ideiglenes fájlokat.
- T04 Akadályozd meg a szükségtelen munkafájlok hosszú távú felhalmozódását.
- T05 Minden új verzió véglegesítése előtt ellenőrizd a projekt tárhelyhasználatát.
- T06 A szükséges Python-környezeteket, függőségeket és hasznos gyorsítótárakat ne töröld szükségtelenül.
- T07 Végleges exportált fájlokat, felhasználói adatokat, eredeti forrásfájlokat és szükséges modelleket ne törölj.
- T08 Más alkalmazások fájljaihoz ne nyúlj.
- T09 Bizonytalan esetben törlés előtt kérj jóváhagyást.
- T10 Az elvégzett takarításról és az esetlegesen megmaradt munkafájlokról számolj be.

A T03 az alkalmazás szabályos kilépésére vonatkozik. A fejlesztő kézi takarítására T01 érvényes. Ellenőrizd a tulajdonost és a tényleges útvonalat, ne kövess átirányítást. Várd meg a háttérmunka végét. Zárolt vagy összeomlásból maradt fájlt jelents, ne üríts teljes temp könyvtárat. Ne készíts fölösleges környezetmásolatot vagy ismételt nagy exportot. Kiadás előtt külön összesítsd a környezetek, mentések, cache-ek és munkafájlok méretét az engedélyezett körben.

Mentés előtt ellenőrizd a meglévő példányok érvényességét és a szabad helyet. Kerüld a szükségtelen mentéseket és a nagy fájlok többszörözését. A kötelező visszaállítási példányt őrizd meg.

### Stable – kizárólag F06 és F07 külön jóváhagyott kiadási kivétele

Csak az azonosított Development-verzió összes előírt funkcionális, biztonsági és részletes környezeti tesztjének dokumentált sikere után kezdhető meg a frissítés.

1. Rögzítsd a forrásverziót, célt, fájllistát, teszteredményeket, helyigényt és visszaállítási tervet. A Stable olvasásához és frissítéséhez külön engedély kell. Az eredeti alkalmazás érintetlen marad.
2. Leállított alkalmazás mellett biztosíts ellenőrzött, privát visszaállítási példányt és fájllenyomatokat. Őrizd meg a helyi beállításokat és adatokat. Ellenőrizhető mentés nélkül ne frissíts.
3. Csak a jóváhagyott kiadási fájlokat vidd át. Ne szinkronizáld a teljes Development mappát. Ellenőrizd a lenyomatokat, a környezetet és az engedélyezett indítási próbát.
4. Hiba esetén állítsd le a kiadást. Kifejezett visszaállítási engedéllyel állítsd vissza az előző fájlokat, ellenőrizd az egyezést és a működést. Dokumentáld az eredményt. Mentést csak külön döntéssel törölj.

## HypoxiaHRVStudio – C. Alkalmazásspecifikus szabályok

Szabályzatverzió 1.0

- Személyes mérést, nyers BLE-adatot, baseline-t, riportot, hangjelölőt és helyi konfigurációt ne olvass fejlesztési célból, ne másolj, ne naplózz, ne tölts fel és ne írj felül. Őrizd meg a személyes adattárak útvonalait, ne jelenítsd meg és ne irányítsd át őket.
- Kizárólag a helyi konfiguráció célzott, csak olvasási ellenőrzése engedélyezhető külön jóváhagyással. Személyes mérési adatot ne olvass be, a jelentésben személyes útvonalat ne jeleníts meg.
- A Development és a Stable tesztelése egyaránt kizárólag egymástól és az éles adattáraktól elkülönített szintetikus adatokkal történhet, kézi próbánál is. A Development összes tesztadata kizárólag elkülönített .test-data területre kerülhet. Ellenőrizd a tényleges célhelyet minden írás előtt. Átirányítás vagy bizonytalan elkülönítés esetén állj le. A mintakonfiguráció ne tartalmazzon személyes útvonalat.
- Automatizált teszt kizárólag szintetikus adatokkal és szimulált Bluetooth-kapcsolattal történhet. Valódi Bluetooth-keresés és kapcsolódás csak külön jóváhagyott kézi próbában megengedett.
- Mérési és számítási algoritmust, küszöböt vagy baseline-képzést csak külön felhasználói jóváhagyással módosíts. A hardverpróba engedélye erre nem terjed ki.

Az A és B rész védelmei érvényben maradnak. Ütközés esetén állj meg és kérj döntést.
