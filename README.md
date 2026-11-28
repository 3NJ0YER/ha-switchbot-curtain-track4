<p align="center"><img src="docs/images/icon-256.png" alt="Icon" width="128"></p>

# SwitchBot Curtain Track 4 (Bluetooth) for Home Assistant

[![Validate](https://github.com/3NJ0YER/ha-switchbot-curtain-track4/actions/workflows/validate.yml/badge.svg)](https://github.com/3NJ0YER/ha-switchbot-curtain-track4/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz/docs/faq/custom_repositories)

[Deutsch](#deutsch) · [English](#english)

---

## Deutsch

Custom-Integration für den **SwitchBot Curtain Track 4**: lokal über Bluetooth, **ohne SwitchBot-Hub** und ohne Cloud im Betrieb.

Die offizielle SwitchBot-Integration von Home Assistant unterstützt dieses Modell bisher nicht (Stand November 2026). Der Curtain Track 4 nimmt nur **verschlüsselte** Befehle an (gleiches Verfahren wie bei den SwitchBot-Schlössern). Diese Integration nutzt dafür die Bibliothek PySwitchbot, die in Home Assistant schon enthalten ist, und sendet die Befehle des Curtain 3.

> **Status: getestet mit einem einzigen Gerät** (ein Curtain Track 4, Home Assistant 2026.11, Steuerung über ESPHome-Bluetooth-Proxies). Protokoll und Befehle stammen aus einer laufenden Installation; Version 0.1.0 mit Config Flow ist durch automatische Tests abgedeckt. Andere Firmware-Versionen können sich anders verhalten. Rückmeldungen über Issues sind willkommen.

### Funktionen

- Bluetooth-Discovery: Home Assistant findet den Vorhang von selbst.
- Einrichtung in der Oberfläche (Config Flow), mehrere Vorhänge möglich.
- Schlüssel wahlweise **über das SwitchBot-Konto abrufen** (E-Mail + Passwort, einmalig) oder **selbst eingeben** (Schlüssel-ID + Schlüssel). Gespeichert werden nur Schlüssel-ID und Schlüssel, **nie das Passwort**.
- Erneute Anmeldung (Re-Auth), wenn der Vorhang den gespeicherten Schlüssel ablehnt; Schlüssel jederzeit über „Neu konfigurieren“ austauschbar.
- Entitäten pro Gerät:
  - `cover` – öffnen, schließen, stoppen, Position setzen; zeigt „öffnet/schließt“ an
  - `sensor` Akku (%)
  - `sensor` Signalstärke (RSSI, dBm)
- Optionen: **Laufrichtung umkehren** und **Endlagen-Toleranz** (Standard 2 %: der Vorhang gilt als geschlossen, wenn er höchstens 2 % vor der Endlage steht).

### Voraussetzungen

- Home Assistant **2026.10** oder neuer (entwickelt mit 2026.11).
- Ein Bluetooth-Adapter oder ein **ESPHome-Bluetooth-Proxy mit aktiven Verbindungen** in Reichweite des Vorhangs.
- Der Vorhang ist in der SwitchBot-App eingerichtet (nötig, um den Schlüssel zu erhalten).

### Installation über HACS

1. HACS öffnen → Menü (⋮) → **Benutzerdefinierte Repositories**.
2. `https://github.com/3NJ0YER/ha-switchbot-curtain-track4` eintragen, Typ **Integration**, hinzufügen.
3. „SwitchBot Curtain Track 4 (Bluetooth)“ herunterladen.
4. Home Assistant neu starten.

Manuell: Ordner `custom_components/switchbot_curtain_track4` nach `config/custom_components/` kopieren und neu starten.

### Einrichtung

1. Nach dem Neustart erscheint der Vorhang unter **Einstellungen → Geräte & Dienste** als „Entdeckt“. Alternativ: **Integration hinzufügen** → „SwitchBot Curtain Track 4“.
2. Wählen, wie der Schlüssel angegeben wird:
   - **SwitchBot-Konto:** E-Mail und Passwort des Kontos, in dem der Vorhang angelegt ist. Die Daten werden nur für diesen einen Abruf verwendet.
   - **Manuell:** Schlüssel-ID (2 Hex-Zeichen) und Schlüssel (32 Hex-Zeichen), z. B. wenn du ihn schon mit einem anderen Werkzeug ausgelesen hast.
3. Die Integration baut eine Verbindung auf und prüft den Schlüssel am Gerät. Danach ist der Vorhang eingerichtet.

Optionen (Laufrichtung, Endlagen-Toleranz): **Geräte & Dienste → SwitchBot Curtain Track 4 → Konfigurieren**.

Umstieg von einer eigenen YAML-Lösung: den alten `cover:`-Eintrag und den alten Ordner unter `custom_components` entfernen, neu starten, dann wie oben einrichten. Die Entitäts-ID ändert sich dabei; Automationen ggf. anpassen.

### Einschränkungen und Unsicherheiten

- **Getestet mit einem Gerät.** Firmware-Updates von SwitchBot können das Funkprotokoll ändern.
- **Modell-Erkennung:** Der Curtain Track 4 wird an den letzten vier Bytes seiner Service-Daten (UUID `FD3D`) erkannt: `00 10 C8 E0` (Produkt-ID `0x10C8E0`). Neuere SwitchBot-Produkte nutzen alle dieses Schema (z. B. Hub 3 = `00 10 B9 40`); PySwitchbot 3.15.1 kennt die ID des Curtain Track 4 nicht. Die Variante mit führendem `01` wird ebenfalls akzeptiert, wurde aber nicht beobachtet. Der Matcher in `manifest.json` grenzt nur auf SwitchBot-Geräte ein (Hersteller-ID 2409 + Service-Daten `FD3D`), die genaue Prüfung passiert im Config Flow.
- **Akku** wird aus Service-Daten-Byte 2 gelesen. Im Herstellerdaten-Byte 12 stand bei Tests derselbe Wert; welches Feld SwitchBot offiziell meint, ist nicht dokumentiert.
- **Re-Auth:** Ein falscher Schlüssel ist von einer schlechten Funkverbindung nicht sicher zu unterscheiden. Die Integration prüft den Schlüssel erst nach zwei unbestätigten Befehlen in Folge und startet die erneute Anmeldung nur, wenn das Gerät den Schlüssel dabei ausdrücklich ablehnt.
- Die Laufrichtung (öffnet/schließt) wird aus der Positionsänderung bzw. dem Fahrziel abgeleitet, das Gerät meldet sie nicht direkt.
- Keine Unterstützung für Lichtsensor, Kalibrierung, Geschwindigkeit oder gekoppelte Vorhänge.
- Die SwitchBot-Kontoanmeldung nutzt dieselbe inoffizielle Schnittstelle wie die offizielle HA-Integration für Schlösser; wenn SwitchBot sie ändert, bleibt die manuelle Eingabe.
- Sobald die offizielle SwitchBot-Integration das Modell unterstützt, sollte man dorthin wechseln.

### Sicherheit und Haftung

- Nutzung auf eigene Gefahr; es gilt der Gewährleistungs- und Haftungsausschluss der [MIT-Lizenz](LICENSE).
- Bluetooth-Befehle können ausbleiben oder zu spät ankommen, und die angezeigte Position kann von der echten abweichen. **Verlass dich nicht allein auf diese Integration**, wenn ein Vorhang Fluchtwege, Türen, Fenster oder andere sicherheitsrelevante Dinge freigeben oder verdecken soll. Plane in solchen Automationen eine Rückfallebene ein (z. B. Position prüfen, Zeitlimit, Benachrichtigung).
- Ein fahrender Vorhang kann Gegenstände, Kinder oder Haustiere einklemmen oder mitziehen. Die Hinweise des Herstellers zum Gerät gelten unverändert.

### SwitchBot-Konto und inoffizielle Schnittstelle

- Der Schlüsselabruf über das SwitchBot-Konto nutzt eine **nicht öffentlich dokumentierte Schnittstelle** von SwitchBot (dieselbe wie PySwitchbot und die offizielle Home-Assistant-Integration für SwitchBot-Schlösser). Ob das mit den Nutzungsbedingungen von SwitchBot vereinbar ist, liegt in deiner Verantwortung; SwitchBot kann die Schnittstelle jederzeit ändern oder sperren.
- Benutze nur dein eigenes Konto und deine eigenen Geräte. E-Mail und Passwort werden nur für diesen einen Abruf an SwitchBot gesendet und nicht gespeichert.
- Wer die Cloud ganz meiden will, wählt die **manuelle Eingabe** von Schlüssel-ID und Schlüssel. Im Betrieb spricht die Integration ohnehin nur lokal per Bluetooth mit dem Vorhang.

Kein offizielles Produkt von SwitchBot / Wonderlabs, nicht von ihnen geprüft oder unterstützt. „SwitchBot“ ist eine Marke ihres Inhabers und wird hier nur genannt, um die Kompatibilität zu beschreiben.

---

## English

Custom integration for the **SwitchBot Curtain Track 4**: local Bluetooth control, **no SwitchBot hub** and no cloud during operation.

Home Assistant's official SwitchBot integration does not support this model yet (as of November 2026). The Curtain Track 4 only accepts **encrypted** commands (same scheme as the SwitchBot locks). This integration uses PySwitchbot, which already ships with Home Assistant, and sends Curtain 3 commands.

> **Status: tested with a single device** (one Curtain Track 4, Home Assistant 2026.11, ESPHome Bluetooth proxies). Protocol and commands come from a working installation; version 0.1.0 with the config flow is covered by automated tests. Other firmware versions may behave differently. Feedback via issues is welcome.

### Features

- Bluetooth discovery.
- UI setup (config flow), multiple curtains supported.
- Encryption key either **retrieved from your SwitchBot account** (email + password, once) or **entered manually** (key ID + key). Only key ID and key are stored, **never the password**.
- Re-authentication when the curtain rejects the stored key; the key can be replaced at any time via "Reconfigure".
- Entities per device:
  - `cover` – open, close, stop, set position; reports opening/closing
  - `sensor` battery (%)
  - `sensor` signal strength (RSSI, dBm)
- Options: **reverse direction** and **end position tolerance** (default 2 %: the curtain counts as closed when it is within 2 % of the closed end).

### Requirements

- Home Assistant **2026.10** or newer (developed on 2026.11).
- A Bluetooth adapter or an **ESPHome Bluetooth proxy with active connections** in range of the curtain.
- The curtain is set up in the SwitchBot app (needed to obtain the key).

### Installation via HACS

1. Open HACS → menu (⋮) → **Custom repositories**.
2. Add `https://github.com/3NJ0YER/ha-switchbot-curtain-track4`, type **Integration**.
3. Download "SwitchBot Curtain Track 4 (Bluetooth)".
4. Restart Home Assistant.

Manual: copy `custom_components/switchbot_curtain_track4` to `config/custom_components/` and restart.

### Setup

1. After the restart the curtain shows up as "Discovered" under **Settings → Devices & services**. Or: **Add integration** → "SwitchBot Curtain Track 4".
2. Choose how to provide the key:
   - **SwitchBot account:** email and password of the account the curtain belongs to. They are only used for this one request.
   - **Manual:** key ID (2 hex characters) and key (32 hex characters).
3. The integration connects and checks the key on the device, then creates the entry.

Options (direction, end tolerance): **Devices & services → SwitchBot Curtain Track 4 → Configure**.

### Limitations and open questions

- **Tested with one device.** SwitchBot firmware updates may change the protocol.
- **Model detection:** the Curtain Track 4 is recognised by the last four bytes of its `FD3D` service data: `00 10 C8 E0` (product id `0x10C8E0`). Newer SwitchBot products all use this scheme (e.g. Hub 3 = `00 10 B9 40`); PySwitchbot 3.15.1 does not know the Curtain Track 4 id. A leading `01` is accepted too but was not observed. The `manifest.json` matcher only narrows discovery to SwitchBot devices (manufacturer id 2409 + `FD3D` service data); the exact check happens in the config flow.
- **Battery** is read from service data byte 2. Manufacturer data byte 12 carried the same value in tests; which one is authoritative is undocumented.
- **Re-auth:** a wrong key cannot be told apart reliably from a bad radio link. The key is only checked after two unconfirmed commands in a row, and re-auth starts only if the device explicitly rejects it.
- Opening/closing is derived from position changes and the target position; the device does not report it directly.
- No support for light sensor, calibration, speed or paired curtains.
- Account login uses the same unofficial endpoint as the official HA integration for locks; if SwitchBot changes it, manual entry still works.
- Once the official SwitchBot integration supports this model, prefer that one.

### Safety and liability

- Use at your own risk; the warranty and liability disclaimer of the [MIT license](LICENSE) applies.
- Bluetooth commands can be lost or delayed, and the reported position can differ from the real one. **Do not rely on this integration alone** when a curtain must clear or cover escape routes, doors, windows or anything else safety-relevant. Add a fallback to such automations (e.g. check the position, use a timeout, send a notification).
- A moving curtain can trap or drag objects, children or pets. The manufacturer's safety instructions still apply.

### SwitchBot account and unofficial API

- Retrieving the key with your SwitchBot account uses an **undocumented SwitchBot API** (the same one used by PySwitchbot and Home Assistant's official integration for SwitchBot locks). Whether this complies with SwitchBot's terms of service is your responsibility; SwitchBot may change or block it at any time.
- Only use your own account and your own devices. Email and password are sent to SwitchBot for this one request only and are not stored.
- To avoid the cloud entirely, choose **manual entry** of key ID and key. During operation the integration only talks to the curtain locally via Bluetooth.

Not affiliated with, endorsed or supported by SwitchBot / Wonderlabs. "SwitchBot" is a trademark of its owner and is used only to describe compatibility.

### Protocol notes

| Source | Byte | Meaning |
| --- | --- | --- |
| Manufacturer data, id 2409 | 0–5 | device MAC |
| | 8 (bits 0–6) | position, 0 = open, 100 = closed |
| | 8 (bit 7) | moving |
| Service data `FD3D` | 2 (bits 0–6) | battery % |
| | last 4 | product id `00 10 C8 E0` |

Commands (encrypted, PySwitchbot `SwitchbotEncryptedDevice`): move `570f450105ff<pos>`, stop `570f450001`; success when response byte 0 is `01`.

### Development

```bash
pip install -r requirements_test.txt
pytest
```

The GitHub workflow runs hassfest, HACS validation and the tests. Tests need Linux or macOS (Home Assistant's test harness does not run on Windows).

## License

MIT, see [LICENSE](LICENSE).
