# FiiO X5 v1 open-source firmware: sumar de handover

Data handover: 2026-07-19

## Obiectiv

Port Rockbox/open-source pentru primul FiiO X5 (JZ4760B), incarcat exclusiv
din RAM prin USB boot/hwstub. Functionalitatea urmarita este:

- player standalone cu LCD, butoane si rotita;
- USB DAC pentru Windows;
- Dev/debug USB cu control si sync de fisiere;
- storage USB;
- acces stabil la ambele sloturi microSD;
- recovery repetabil fara scrieri persistente.

Nu se scrie in NAND. Nu se ruleaza program/erase/flash. Firmware-ul stock si
recovery-ul stock trebuie sa ramana intacte.

## Starea functionala

- LCD-ul functioneaza, cu orientarea si geometria corecte.
- Randarea dirty-region este mult mai rapida decat redraw-ul integral.
- Meniul Rockbox este utilizabil, iar Dev este profilul USB implicit.
- USB DAC a enumerat in Windows si a redat audio corect in testele live.
- Schimbarea sample-rate-ului este vizibila in UI.
- Dev monitorul functioneaza pe `0525:a4aa` si poate trimite taste, citi
  diagnostice si sincroniza fisiere cand exista un volum montat.
- Revenirea controlata la hwstub din Rockbox este implementata.
- Cardul TF1 este initializat si montat de Rockbox; `Files` din v106 il
  exporta functional prin USB mass storage.
- Linux a enumerat v106 ca disc FAT `TF1`, 58.3 GiB, cu 512-byte sectors.
- Pentru montare nativa Windows, PID `0525:a4af` trebuie scos o data din
  binding-ul persistent `USBIP Shared Device` folosind PowerShell elevat:
  `usbipd unbind --busid <BUSID>`, apoi replug.

Cel mai nou candidat Files validat live este v106:

```text
artifacts/usb-mode-selector-v106/rockbox.x5
  d8d435efefd80d00052f551870e1dbaa00ec54a6fec00a0b0310747cb03aa7f1
```

Nu modifica si nu suprascrie niciun artifact versionat.

v108 este candidatul GPIO/Dev validat live; v106 ramane baseline-ul Files.
v108 adauga in `System -> Debug -> View I/O ports` un dashboard GPIO
read-only, live si paginat pentru cei 166 de pini fizici JZ4760B, cu nivel,
mod GPIO/IRQ/ALT si pull-up/pull-down. Porturile A-F, pin holes, detail view,
TF1 montat si recovery prompt la `fee1:dead` au fost verificate. v107 a fost
superseded din cauza unei suprapuneri de text si a esuat recovery dupa o
sesiune lunga de capturi. Detaliile sunt in
`artifacts/usb-mode-selector-v108/README.md`.

v109 este un diagnostic AXP192 strict read-only pentru identificarea castilor.
A citit serializat `0x64..0x6b`, `0x82..0x84` si `0x90..0x97`, fara activare
ADC sau alta scriere PMIC. Cele 300 de probe (100 `PAIR_1`, 100 `EMPTY`, 100
`PAIR_2`) au fost identice: `adc=0000000000000000`, `enable=cf80b2`,
`control=07a0070700000000`, `g=0/0/0/0`. Configuratia mostenita nu ofera un
fingerprint static; clasificarea sigura ramane `UNKNOWN`. Datasetul este in
`x5-research/headphone-fingerprints/v109/`, iar recovery prompt a revenit la
`fee1:dead`.

v110 a incercat activarea temporara pe toate cele patru GPIO ADC, dar `0x95`
(GPIO3) nu a confirmat modul ADC. Tranzactia s-a oprit inainte de ADC enable,
a restaurat exact baseline-ul si a revenit prompt in hwstub.

v111 a exclus GPIO3 si a validat live masurarea reversibila GPIO0-2. Cele 624
de probe din doua booturi au avut restore exact la fiecare tranzactie. GPIO2
separa clar mufa goala (`3591..3598`) de o pereche conectata (`1798..1804`),
dar Pair 1 si Pair 2 au acelasi interval si se suprapun si pe GPIO0/1. Asadar
prezenta castilor este detectabila, identitatea perechii nu este; clasificarea
ramane `UNKNOWN` si nu se aplica profil de volum. Datasetul si analiza sunt in
`x5-research/headphone-fingerprints/v111/`.

v112 a fost respins: square wave-ul repetat a produs click-uri/parait si a
lasat DAC-ul activ dupa saltul in hwstub. v113 a reparat recovery-ul prin
`mixer_reset()` si `audiohw_close()` inainte de jump; testul fara ton a revenit
la `fee1:dead` complet silentios.

v114 adauga numai `hpfps`: un sinus PCM continuu de 37 Hz, 800 ms, amplitudine
512, cu fade-in/out de 100 ms si un singur start/stop. Pair 1 x1 si Pair 2 x2
au avut `rc=0`, restore exact si recovery silentios. Pair 2 a reprodus un
interval ingust, dar traiectoria Pair 1 a coborat spre acelasi interval;
datasetul nu permite separare held-out sigura si verdictul ramane `UNKNOWN`.
Audibilitatea nu este criteriu si amplitudinea nu se mareste pentru utilizator.
Dashboardul JZ `View I/O ports` nu afiseaza AXP192 GPIO0-2 folosite de
fingerprint si nu exista un pin JZ cunoscut pentru identitatea castilor.

Dupa explorarea v114, utilizatorul a oprit fizic playerul; payloadul RAM si
hwstub-ul parcat au disparut.

Research-ul offline ulterior este pastrat in
`x5-research/overnight-research-2026-07-19/` si a gasit trei corectii critice:

- hwstub-ul `0x82000000..0x82003194` se suprapune cu arena audio alocabila v114
  `0x80347f7c..0x83e00000`; urmatorul candidat trebuie sa rezerve recovery-ul
  inaintea oricarui soak sau memory pressure;
- toate imaginile stock FW2.0/2.6/2.7 comanda PA25 pentru line mute, nu PB25
  ca sursa Rockbox curenta; corectia trebuie izolata dupa fixul recovery;
- stock configureaza GPIO3 ADC prin `(old_95 & 0x7c) | 0x83`. v110 a omis
  bitul obligatoriu `0x95[7]`, deci rezultatul sau este neconcludent, nu dovada
  ca GPIO3 nu suporta ADC. `0x95` ramane read-only pana la clarificarea efectului
  comun GPIO3/GPIO4/external-charge.

Niciuna dintre aceste corectii nu sustine identificarea perechii. Verdictul
ramane `UNKNOWN`.

v115 este construit si verificat offline ca primul fix de recovery: numai
pentru X5, `audiobufend` este limitat la `0x81fff000`, lasand o garda de 4 KiB
inaintea hwstub-ului existent la `0x82000000`; codec/plugin raman la
`0x83e00000/0x83f00000`. ELF map, segmentele LOAD, hashul integral al
hwstub-ului, ABI-ul si verifierul au trecut. Live, full ROM/self-test si Dev
cu TF1 montat au trecut; cei `0x3194` bytes ai stub-ului au avut hashul auditat
si au fost identici byte-for-byte inainte si dupa recovery prompt la
`fee1:dead`. v115 este acceptat pentru recovery prompt protejat; soak-ul lung
playback/DAC/Files ramane necalificat.

v116 este construit si verificat offline cu o singura schimbare peste v115:
line mute trece de la PB25 la PA25, exact ca instructiunile stock din toate
cele trei versiuni auditate. Obiectul compilat, verifierul si documentatia
confirma GPIOA bit 25. Primul test live trebuie sa porneasca din ROM fizic
proaspat, sa fie fara ton/playback si sa verifice read-only PA25/PB25 dupa
recovery; nu se mosteneste starea GPIO lasata de v115. Testul cold a trecut:
PA25 a ramas GPIO output cu latch high, PB25 input cu latch low, full stub a
ramas identic si userul nu a auzit click/buzz. Totusi PA25 `PXPIN` a ramas low
in cinci citiri, deci comanda pinului este acceptata, dar line-out/mute
functional ramane necalificat pana la un test separat. Intr-o a doua lansare
verificata integral, utilizatorul a redat local MP3 si WAV de pe TF1 cu mai
multe casti, fara click, distorsiune sau blocare. Recovery controlat a revenit
la `fee1:dead`, iar stub-ul complet a ramas identic cu hashul auditat. FLAC,
AAC/M4A, Opus, soak lung si line-out raman necalificate. v116 a fost apoi
incarcat/verificat integral din nou si lasat ruland RAM-only in Dev
`0525:a4aa` pentru utilizare normala; power-off elimina payloadul si stub-ul.

Host-side, `jzboot.py` a fost intarit sa citeasca si sa compare fiecare byte
inainte de orice call/jump; vechea verificare rara la 64 KiB a fost eliminata.
Live in hwstub, intreaga imagine v116 de 1.134.676 bytes a fost verificata in
17,438 s fara executie, apoi stub-ul de 12.692 bytes a fost verificat integral.
Detalii: `x5-research/HOST_FULL_RAM_VERIFY.md`.

Pe 2026-07-20 a fost extras read-only si de doua ori X-Boot-ul stock din NAND,
paginile nominale `0x400..0x5ff`. Cele doua imagini de 1 MiB sunt identice,
SHA-256
`40b67b4d30926e952d49eb3a61810097721c4ded60bff2ebc709bb37e5003454`.
X-Boot confirma o ramura RAM-only separata: cauta `factory.x5`, il citeste la
`0x80001000`, aplica XOR-ul cu tabela de prime si executa acea adresa inaintea
fallback-ului persistent `x5.fw`. NAND nu a fost modificat.

`artifacts/sd-factory-hwstub-v1/` a validat live primul boot autonom bounded:
cardul FAT32 verificat continea `factory.x5` si niciun `x5.fw`; gestul cold
upper-left/Shortcuts a produs direct `fee1:dead`, hwstub 4.3/JZ4760B. Dupa
power-off si scoaterea cardului, stock a pornit normal. Ramura factory RAM-only
este deci acceptata, iar NAND a ramas neatins.

`artifacts/sd-factory-rockbox-v1/` a trecut apoi si launch-ul SD/X-Boot:
bundle-ul encodat a pornit direct v116 Dev `0525:a4aa`, iar recovery-ul copiat
la `0x82000000` a revenit exact cu toti cei 12.692 B si SHA-ul auditat. Totusi
TF1 nu s-a montat dupa handoff: `d0=1`, PF7/card detect/MSC1 si clock parent
corecte, dar init s-a oprit cu `rc=19`/response-header mismatch la CMD6, iar
sector0 a esuat. O a doua lansare v116 din recovery a reprodus defectul.
Prin urmare bootul si recovery sunt acceptate, dar v1 este respins ca player
autonom utilizabil.

Auditul X-Boot a localizat cauza dominanta: dupa close, la `0x82012780`, X-Boot
scrie PF7 low prin `0xb0010518` inainte de XOR/jump. v1 lasa rail-ul low in
timpul tuturor SHA-urilor si v116 il ridica doar cu 10 ms inainte de init.
`artifacts/sd-factory-rockbox-v2/` adauga o singura scriere atomica PF7 high la
`0xb0010514` inainte de SHA. Offline si regresia RAM completa boot/recovery au
trecut, dar cold SD a reprodus exact esecul CMD6/unmounted din v1. Cu v116 inca
ruland si cardul nemontat, scoaterea TF1 pentru trei secunde si reintroducerea
au produs imediat `init=1`, capacitatea corecta, sector0 FAT32/`55aa` si
`mounted=1`. Deci timpul PF7-high nu ajunge.

`artifacts/sd-factory-rockbox-v3/` este candidatul unic rezultat: opreste
bounded clockul extern MSC1, izoleaza toate PD20..PD25 ca input/no-pull, tine
PF7 low pe durata SHA/copy/SHA, apoi il ridica o data si lasa v116 neschimbat
sa remuxeze/reseteze controllerul. Count/timer, CPM write, MSC command/reset,
NAND si orice schimbare v116 sunt interzise. Offline a trecut inclusiv
revizuirea disassembly-ului, iar doua bootari cold independente sunt acum
acceptate: ambele au enumerat Rockbox Files `0525:a4af`, au expus LUN TF1 cu
122.191.872 sectoare de 512 B, si au revenit cu hash exact al recovery. Intre
rulari, stock a pornit normal fara card. v3 este acceptat pentru boot autonom
TF1/Files/recovery; TF2, dual-SD, codecuri/soak si line-out raman necalificate.
Detalii: `x5-research/SD_TEMP_BOOT.md` si README-urile artefactelor factory.

`artifacts/sd-factory-rockbox-v4/` integreaza v119 peste acelasi loader v3.
Deoarece v119 se termina la `0x8011b0d4`, recovery-source a fost mutat izolat
la `0x8011c000`, cu 3.884 bytes zero intre ele; destinatia ramane protejata la
`0x82000000`. Layoutul, XOR roundtrip, disassembly/MMIO si review-ul independent
au trecut. `factory.x5` v4 are 1.171.860 bytes si SHA-256
`b5996e373c3d7df1615a141eb1263520a0fdb2bbf13b68972ddefd1f6c308178`.
A fost copiat transactional pe TF1 extern, sincronizat si demontat, dar nu a
fost lansat cold; fisierul exact v4 a fost ulterior salvat byte-identic pe host
inainte de inlocuirea cu v5. `fast-on` este interzis in toate testele v119.

`artifacts/sd-factory-rockbox-v5/` integreaza exact v142 peste loader-ul
acceptat v3/v4. Schimba numai lungimea `0x1170d4 -> 0x117b74` si digestul
payload-ului; recovery-source ramane `0x8011c000`, cu 1.164 bytes zero dupa
capatul v142 `0x8011bb74`. Disassembly-ul de 447 instructiuni difera fata de v4
intr-o singura instructiune de lungime; toate MMIO/ordine/limite/recovery/cache
raman identice. Pachetul imuabil are 29 fisiere/28 hash-uri; `factory.x5` are
1.171.860 bytes si SHA-256
`ff443bdaa621d0bfc00dd7ccecc244eb11ef49ab7250a3c9540ac1cc509f41fc`.
Dupa review GO si cererea explicita a utilizatorului, v5 a fost copiat
transactional pe TF1: temporar netrigger, sync/hash, replace numai root
`factory.x5`, sync/hash si unmount. Vechiul v4 exact a fost salvat off-card.
Dupa un reset fizic izolat al TF1 in hwstub si relansare v142 RAM-only,
verificarea read-only a confirmat capacitate exacta, FAT32/`55aa`, trigger unic
si fisier byte-identic cu artefactul; Files→Dev si recovery-ul complet au trecut.
Pe 2026-07-25, dupa `autorizez` si confirmarea TF2 absent, un singur cold X-Boot
cu Shortcuts a pornit direct v5 Files `0525:a4af` fara upload host. LUN0 a avut
512 B / 122.191.872 blocuri si sector0 FAT32/`55aa` exact, LUN1 gol; Files→Dev
a confirmat mount autonom `<microSD0>` cu capacitatea exacta. Recovery-ul complet
de 12.692 bytes a ramas byte-identic, iar dupa scoaterea TF1 utilizatorul a
confirmat boot stock normal (`stock pornit`). v5 este acceptat pentru acest cold
launch/mount/recovery/stock return; repetabilitatea, TF2, playback, recording si
writes raman necalificate. Dovezi: `x5-research/sd-factory-rockbox-v5-deploy/`
si `x5-research/sd-factory-rockbox-v5-live/`.

v117 este acum construit, revizuit adversarial si impachetat numai offline in
`artifacts/usb-mode-selector-v117/`. Pentru profilul DAC foloseste PID nou
`0525:a4b0`, elimina Feature Unit-ul UAC care putea modifica gain-ul DAP,
adauga numai comenzi HID media si transmite metadata transactional prin
rapoarte HID Feature de 64 bytes, separat de PCM. Fixurile finale resping
transferuri EP0 OUT scurte, tranzactii partiale/UTF-8 invalid, requesturi UAC
malformate si curse de lifecycle HID; companionul limiteaza UTF-8 si retrimite
dupa reset/reconnect. Build-ul soft-float, cele sase teste host, verifierul,
ZIP-ul cu 39 codecuri si review-ul final au trecut. Imaginea are SHA-256
`9386f3a6f1f5f34817cf8f73e3660e708e51be207d360d03914c7aa5a9bd1efa`.
Nu a fost lansata pe player si nu a fost validata in Windows; v116 ramane
baseline-ul audio live. Nu s-a facut nicio operatie hardware/card/NAND.

v118 extinde offline v117 cu PCM stereo 16-bit la 88,2/96 kHz sub PID nou
`0525:a4b1`. Pachetul maxim este exact 384 B/ms, sub FIFO-ul directional de
512 B; clockurile calculate sunt 88.194,444 Hz (-63 ppm) si 95.982,143 Hz
(-186 ppm), cu BCLK 64fs. Tranzitiile de rata sunt serializate cu recorderul
pentru a preveni WAV-uri cu rate amestecate sau restart dupa anulare. Build-ul,
39 codecuri, verifierul si review-ul functional final au trecut; artifactul
imuabil este `artifacts/usb-mode-selector-v118/`, imagine SHA-256
`791af495391609029713c05bb463859b038adfd5f119870b69428773c6afa1f3`.
Este offline-only si nelansat. 24-bit, 176,4/192 kHz, UAC2 si DSD nu sunt
incluse; acestea cer audit separat AIC/DMA/USB, iar DSD necesita dovada rutarii
pinilor dedicati PCM1792A.

v119 este baseline-ul live de masurare pentru pipeline-ul LCD. Adauga contoare
64-bit si rate `REQ/s`, `PRES/s`, `FLUSH/s`, `kpix/s`, unchanged si failed in
Dev `lcd`; `PRES/s` inseamna requesturi complet terminate, nu VSYNC/FPS vizual.
In sarcina exacta 10 Down + 10 Up, GPIO a masurat 20 REQ/s, 17 PRES/s,
32 FLUSH/s, 248 kpix/s, zero failures si CPU 100% ocupat. Idle-ul a fost curat,
100% idle si 43,4 C. Recovery-ul controlat a pastrat exact toti cei 12.692 bytes
ai hwstub-ului, SHA-256 `e302fe3e3a6313b4cb38f8344c12276804388eed8046956bc666a403840b09d5`.
Artifactul v119 ramane imuabil.

v120 a izolat primul enable fast-PIO manual: `fast-on` trebuia sa seteze ready
numai dupa un probe bounded begin/end fara pixeli. Build-ul, verifierul si
review-ul au trecut, iar imaginea RAM a fost citita integral inapoi inainte de
salt. Totusi primul si singurul `fast-on` a blocat LCD-ul, CDC-ul si butoanele,
desi Dev `0525:a4aa` a ramas enumerat. v120 este **respins si nu se relanseaza**;
recovery fizic ROM a fost necesar. Utilizatorul a reintrat in `601a:4760`, iar
stage-ul DDR RAM-only a restaurat cu succes hwstub 4.3/JZ4760B `fee1:dead`.
Nu s-au facut scrieri card/NAND, `sdprobe`, DAC sau animatii. Urmatorul candidat
trebuie sa izoleze reinitializarea controllerului
de pinmux si sa primeasca audit static/disassembly inainte de alta incercare
live fast-PIO.

v121 este candidatul USB UAC2 curent, verificat si impachetat numai offline in
`artifacts/usb-mode-selector-v121/`. Pentru DAC foloseste PID nou `0525:a4b2`,
IAD/clasa compozita `EF/02/01`, Clock Source UAC2 programabil si control
`CUR/RANGE` pe 32 biti. Pastreaza PCM stereo 16-bit exact la
44,1/48/88,2/96 kHz, adaptive OUT la 1 ms, gain DAP fix, HID media-only si X5
Link; nu adauga feedback, microframes, 24-bit, 176,4/192 kHz sau DSD. Rezerva
388 B pentru payloadul maxim de 384 B plus un frame stereo de toleranta.
Descriptorii compilati au trecut testul exact (118 B Audio, 152 B configuratia
HID+UAC2), verifierul complet si review-ul final. JZ4760 ramane deconectat fizic
pana cand PID-ul, clasa si driverele modului sunt fixate. Imaginea are SHA-256
`1141dd5ba1e67ce2f929ba34d5f8f8a8ea357113a25e74d42fb041ac4cb34b83`.
v121 a fost apoi lansat RAM-only dupa upload si compararea integrala a tuturor
celor 1.143.284 bytes. Inainte de salt, hwstub 4.3/JZ4760B si imaginea recovery
de 12.692 bytes au avut hash-ul auditat exact. Windows a enumerat PID-ul nou
`0525:a4b2` si a legat sanatos `usbaudio2`, parintele `usbccgp`, HID Consumer
Control si HID vendor-defined. Utilizatorul a redat la nivel redus si a
raportat `all cool and clear`; verificarea Windows post-playback a ramas
sanatoasa. Telemetria Dev a dovedit rata reala 48.000 Hz: 5.500.992 bytes,
`dropped=0 underflow=0 overflow=0 alloc_failed=0`. Recovery-ul controlat a
revenit la hwstub 4.3/JZ4760B si toti cei 12.692 bytes au pastrat hash-ul
auditat si au fost identici pre/post. Enumerarea UAC2, PCM 16-bit/48 kHz si
recovery-ul prompt sunt acceptate; 44,1/88,2/96 kHz si X5 Link sunt pending.
v119 ramane baseline-ul live Dev/LCD, iar v116 baseline-ul audio/recovery.

v122 este candidatul USB curent numai offline in
`artifacts/usb-mode-selector-v122/`. Schimba izolat High-Speed la un pachet per
microframe de 125 us: MPS 52 la HS, MPS 388 la FS/OTHER_SPEED si PID nou
`0525:a4b3`. Opt microframe-uri sunt agregate bounded intr-o intrare DSP/ring
de 1 ms, pastrand coada de 128 ms si prebufferul de 16 ms din v121. Numai
grupurile sincronizate cu exact opt pachete valide sunt redate; partial,
7/9-pachete, malformed, overflow si gap sunt respinse si numarate. Cancelarea
endpointului nu este rearmata. Build-ul curat, testele executabile pentru
state-machine/descriptor, verifierul si review-ul final au trecut; imaginea
are SHA-256 `7d7abfbb3b41b5d1cae6f1656ffe6c51cec07544419611669a111ee513eede56`.
v122 a fost lansat RAM-only dupa upload/readback integral. Windows a legat
sanatos `0525:a4b3` la `usbaudio2`, composite si HID. Descriptorul HS citit
live prin WSL confirma adaptive OUT EP1, MPS 52 si interval 1 (125 us).
Utilizatorul a confirmat playback curat 16-bit/48 kHz. Dev a masurat
25.398.360 bytes si 1.058.265 pachete cu zero status error, bad packet/group,
ring drop, underflow final, overflow sau alloc failure. Au existat totusi trei
evenimente tranzitorii de golire/restart a mixerului, neauzite de utilizator;
de aceea v123 trebuie sa separe lifecycle de steady-state si sa obtina zero
depletion inainte de 24-bit. Recovery-ul controlat v122 a pastrat exact toti
cei 12.692 bytes si hash-ul auditat, iar playerul a ramas `fee1:dead` atasat
WSL. `fast-on` ramane interzis.

v123 este candidatul curent numai offline in
`artifacts/usb-mode-selector-v123/`. Schimba doar pragul target-gated de
prebuffer: 48 intrari daca motorul PCM ruleaza si 96 daca este oprit, suficient
pentru una/doua cereri atomice de mixer JZ4760 inclusiv la 88,2/96 kHz. Ring-ul
ramane 128 (127 utilizabile), transportul microframe si PCM 16-bit raman exact
v122, iar PID-ul nou este `0525:a4b4`. Build-ul curat, testele exacte de
policy/microframe/descriptor, verifierul si review-ul final au trecut;
imaginea are SHA-256
`d70b4e97e6b6ab330ed63d1af2fb742542dc7964230ca841d93eee40aca560de`.
Recovery-pre si upload/readback integral au trecut, iar Windows a legat
sanatos PID-ul nou `0525:a4b4` la `usbaudio2`, composite si HID. Run 1 a fost
ulterior clarificat de utilizator ca nefiind testul cerut si nu califica v123.
Run 2 a avut sunet bun; ultima sesiune 48 kHz a transportat 310.198 pachete cu
zero status, bad packet/group, frame/ring drop, overflow sau alloc failure.
Trecerea directa DAC activ -> Dev a golit coada si a produs un underflow la
teardown, deci fixul zero-depletion ramane inconcludent, nu respins.
Utilizatorul raporteaza aceleasi artefacte vechi de sampling la 88,2 si 96
kHz; ambele moduri double-rate raman necalificate. Ambele recovery-uri au pastrat exact toti cei 12.692 bytes.
Urmatorul candidat necesita snapshot in-DAC sau reason/index/queue-depth
lifecycle-aware; 24-bit ramane blocat.

v124 este candidatul curent numai offline in
`artifacts/usb-mode-selector-v124/`. Nu schimba audio: adauga doar un raport
HID GET-only de 64 bytes pentru contoare live si registrele read-only PLL1/
I2S/AIC, plus calcul host PLL1/MCLK/BCLK/LRCLK/ppm. PID nou `0525:a4b5`.
Build-ul, testele, verifierul si review-ul final au trecut. Upload/readback,
Windows si raportul live au trecut; primul snapshot activ la 48 kHz a avut
172.071 pachete, toate contoarele zero si LRCLK 47.991,071 Hz (-186,012 ppm).
44,1/48 au ramas stabile. La 88,2 `badgroup` a crescut 59→101, iar la
96 `badgroup` 55→97 si `badpkt` 27→48 in zece secunde; clock-urile erau
corecte si utilizatorul a confirmat microjump-urile. Cauza este gruparea 7/9
produsa de citirea frame-number la completion. Recovery complet a trecut.
v125 este impachetat offline la `artifacts/usb-mode-selector-v125/`: grupeaza
opt completari valide consecutive, fara frame-number, PID `0525:a4b6`.
Build/test/verifier/review au trecut. Live, 88,2 a ramas cu toate contoarele
zero peste +169.245 pachete/20 s si s-a auzit OK; 96 a ramas zero peste
+501.653 pachete/60 s; sesiunea finala a ajuns la 8.778.752 pachete cu toate
erorile in-DAC zero. Cele 77 ring drops dupa detach sunt lifecycle-only.
Recovery complet de 12.692 bytes a trecut; verdictul auditiv explicit final la
96 nu a fost colectat.

v126 este impachetat offline la `artifacts/usb-mode-selector-v126/`. Nu
pretinde 24-bit si nu schimba audio; raportul HID GET-only ID6 expune contractul
live `AIC_FR/AIC_CR` si DMA AIC TX pentru a confirma OSS/PACK16/latimile inainte
de calea directa 24-in-32. PID `0525:a4b7`; testele, verifierul si review-ul au
trecut. Live 48/96 a confirmat OSS16, PACK16=0, SWDH32/DWDH16, unitati DMA
16-byte si DTAR fizic `0x10020034`, cu toate contoarele zero. Recovery complet
a trecut; hardware-ul este sigur in `fee1:dead`.

v127 este impachetat offline la `artifacts/usb-mode-selector-v127/`: S24_LE
real numai 48 kHz, expandat fara truncare in 24-in-32 si trimis direct
OSS24/PACK16=0/DWDH32, cu ownership exclusiv si restore OSS16. PID `0525:a4b8`.
Testele S24/lifecycle/descriptor/verifier si trei review-uri au trecut.
Upload/readback, Windows si baseline idle au trecut. Live, OSS24/PACK16=0/
DWDH32/DS32 au fost active, iar 416.017 pachete au avut toate contoarele
in-stream zero; utilizatorul a raportat sunet exceptional. Meter-ul int16 este
zero intentionat. Recovery complet a trecut. Low 8 bits necesita inca SDATA
capture inainte de afirmatia bit-perfect.

v128 este impachetat offline la `artifacts/usb-mode-selector-v128/`: extinde
izolat aceeasi cale S24 directa la 192 kHz numai pe USB High Speed, PID nou
`0525:a4b9`. Foloseste MPS150, grupuri de opt microframe-uri pana la 1.200 B,
PLL1 516 MHz/MCLK div21/BCLK div2 si pastreaza fallback FS exact 48 kHz.
Capabilitatile locale Rockbox raman 44,1/48/88,2/96. Silence DMA este 384 words
la HS192 si 96 la FS48; fiecare teardown restaureaza clock 48 kHz, OSS16 si
DWDH16 inclusiv daca prebufferul nu a pornit DMA. Buildul, testele, verifierul
complet si review-ul final au trecut. Upload/readback complet si bindingul
Windows nou au trecut, dar primul stream obligatoriu zero S24/192 a blocat
imediat UI/HID, iar USB a disparut ulterior. Nu s-a obtinut telemetry activa si
nu s-a redat muzica. v128 este respins si nu se relanseaza. Reintrarea fizica
ROM si lantul DDR/hwstub validat au restaurat `fee1:dead`, cu toti cei 12.692 B
identici. Ipoteza principala, neconfirmata, este wait-ul PLL1 516 MHz fara
timeout; un succesor trebuie sa foloseasca un raport PLL mai jos si fail-safe
bounded.

v129 a folosit PID `0525:a4ba` si PLL1 172 MHz/MCLK div7/BCLK div2, acelasi
M/N ca baseline-ul validat de 86 MHz, plus polling finit si rollback fail-silent.
Offline a trecut, dar primul zero S24/192 a blocat din nou imediat UI/HID; query-ul
HID bounded nu a raspuns. Nu s-a facut retry sau muzica. Ipoteza ca numai PLL516
era cauza este falsificata. v128/v129 sunt respinse si nu se relanseaza. ROM
fizic + DDR/hwstub au restaurat `fee1:dead`, cu toti cei 12.692 B identici.
Urmatorul discriminator nu trebuie sa expuna/stream-uiasca 192 kHz: clock172
trebuie izolat in Dev in afara SET_INTERFACE. v130 a fost diagnosticul one-shot
Serial-only Dev: worker separat dupa reply, o singura excursie PLL172 fara
divider/DMA/stream si rollback exact. Blocantele de lifecycle/evidence au fost
corectate, iar doua audituri finale au aprobat bytes exacti pentru packaging.
Artifactul imuabil `artifacts/usb-mode-selector-v130/` a fost lansat exact o
data RAM-only. Statusul terminal a fost PASS/error zero, iar recordul retinut
citit dupa recovery arata lock target+rollback fresh/stable si restaurare exacta.
Totusi protocolul strict CDC a raspuns `PLL172REC INVALID`: parserul folosea
`%u`/`%c`, conversii absente din Rockbox `sscanf`. Rezultatul ramane
inconcludent/neacceptat; v130 este epuizat si nu se relanseaza. Recovery
controlat a pastrat exact toti cei 12.692 B. v131 repara doar parserul printr-un
parser decimal bounded si un record terminal sintetic; ARM/GO si workerul PLL
lipsesc din ELF-ul final. Singurul run v131 a returnat toate cele 63 cuvinte/
252 B, checksum valid, REFUSED/error `0x100` si `accepting=0` asteptat; recovery
a fost exact. Transportul de evidence este acceptat; v131 nu se relanseaza. v132 a combinat
obiectele hardware v130 byte-identice cu parserul v131, dar singurul ARM a fost
refuzat safe inainte de mutatie (`err=0x20`): CPPCR1 mostenit era `0x48090006`,
cu PLL1 oprit. Nu s-a emis GO/retry, iar recovery exact a trecut. v132 este
inconcludent si epuizat. v133 a efectuat singurul run din
`artifacts/usb-mode-selector-v133/`: dupa reset fizic ROM/power, CPPCR1 cold si
Dev au fost exact `0x480900c5`; un ARM/GO a produs PASS strict cu 63 cuvinte,
`before_cppcr1=480900c5`, target/rollback calificat `3/3` si recovery complet
exact. Este acceptat numai pentru excursia PLL172 unloaded, epuizat si nu se
relanseaza; nu accepta 192 kHz sau audio. Un audit a creat ulterior un `.pyc`
ne-manifestat in snapshot-ul artifactului; payloadul si cele 66 intrari declarate
raman verificate, iar artifactul nu se modifica. v134 a fost un build numai
offline, niciodata impachetat/lansat, respins de review deoarece restaurarea
reactiva STPBK/BCLK inainte de validarea CDR restaurat. v135 a corectat aceasta
ordine, dar review-ul pre-package a cerut blocarea in cod a comenzilor Dev
nerelevante; nici v135 nu a fost impachetat/lansat. v136 a adaugat whitelist-ul,
dar review-ul pachetului a gasit ca ramurile TARGET_TIMEOUT/PASS_AMBIGUOUS nu
reaplicau explicit envelope fail-silent; nici v136 nu a fost impachetat/lansat.
v137 a finalizat unicul test autorizat RAM-only cu reset fizic din
`artifacts/usb-mode-selector-v137-mclk/`: preflight cold/Dev exact
`480900c5/c000000e/00000010`, ARM token `<TOKEN>`, un singur GO si record v2
strict PASS la phase 18/error zero, cu calificare MCLK/BCLK-stop `0xf`.
Recovery-ul imediat a pastrat identic toti cei 12.692 bytes. Acceptarea este
numai pentru tranzitia MCLK la nivel de registre cu BCLK oprit/restaurare exacta;
nu dovedeste waveform fizic, analog/audio, BCLK divider, AIC/DMA/UAC sau 192 kHz.
v137 este epuizat si nu se relanseaza; evidence:
`x5-research/v137-mclk-live/`. Auditul post-copy a verificat 71 intrari; o
linie prose imuabila din review spune 70, documentata extern fara remanifestare.
v138 a finalizat unicul diagnostic BCLK divider RAM-only din
`artifacts/usb-mode-selector-v138-bclk/`: cu STPBK mentinut a executat numai
`AIC_I2SDIV` `/4 -> /2 -> /4`. Dupa reset fizic ROM, preflight-ul celor patru
registre a fost exact; un ARM token `<TOKEN>` si un singur GO au produs record
BCLK v1 strict PASS la phase 26/error zero, divider target/restaurat `1/3`,
calificare `0x3f3f`, locks `3/3` si recovery exact de 12.692 B. Evidence:
`x5-research/v138-bclk-live/` (26/26 intrari). v138 este acceptat numai pentru
tranzitia de registru cu BCLK oprit, este epuizat si nu se relanseaza. Nu rezulta
claim de waveform, audio, AIC/DMA/UAC sau 192 kHz.

v139 a finalizat unicul run RAM-only autorizat din
`artifacts/usb-mode-selector-v139-oss24/` (99/99). Pastreaza staging-ul
v137/v138 cu MCLK `/7`, BCLK `/2` oprit si STPBK, apoi a atestat numai
`AIC_CR.OSS` `16→24→16`, cu PACK16 clear si FIFO gol. Preflight-ul exact,
un ARM `17408195`, un GO si recordul O241 phase-34 PASS/error zero au confirmat
tinta `01240000`, restore quiescent `010c0000`, calificare `0x3f3f3f3f` si
baseline final exact; recovery-ul de 12.692 B este identic. Evidence:
`x5-research/v139-oss24-live/` (manifest 24/24). v139 este acceptat numai pentru aceasta
tranzitie software de registru, este epuizat si nu se relanseaza. DMA, replay,
FIFO write/flush, UAC/audio/storage/NAND, BCLK start, waveform si analog raman
excluse.

v140 a finalizat unicul run RAM-only autorizat dupa reset fizic din
`artifacts/usb-mode-selector-v140-bclk-on/` (manifest 108/108). CPPCR1 cold a
fost `480900c5`; preflight-ul Dev exact, un ARM `17408d8e` si un singur GO au
produs B241 v1 sequence-1 PASS la phase 42/error zero. Recordul retine
`I2SCR=00000010` cu BCLK deschis si `00001010` re-oprit, ambele sub OSS24
`01240000` cu calificare `03ff03ff`, plus restore baseline exact. Recovery-ul
imediat a pastrat identic toti cei 12.692 B; evidence este
`x5-research/v140-bclk-on-live/`. v140 este acceptat numai pentru tranzitia
software STPBK clear→set cu mute, DMA inactiv si FIFO gol, este epuizat si nu se
relanseaza. Nu rezulta claim de waveform, analog/audio, SDATA, transfer DMA/FIFO,
UAC, storage, 192 kHz sau bit-perfect.

v141 este rezervat si blocat inainte de implementare pentru diagnosticul DMAC:
manualul JZ4760 deschide clock-ul canalului inainte de configurare, iar AN01
JZ4760B doar numeste `DCKES/DCKEC`; nu exista dovada primara suficienta pentru
acces/retentie cu clock-ul oprit sau ordinea completa
DCKE/DCKES/DCKEC/EN/NDES/request/doorbell. Nu exista sursa, build, artifact ori
run v141; un viitor test DMA va folosi un numar nou dupa documentatie si review.

Pe 2026-07-24, Dev a dovedit cardul TF1 sanatos: 122.191.872 sectoare, sector0
FAT32 cu `55aa`, `<microSD0>` montat. Dupa initializarea recorderului din DAC,
Files a raportat exact `exclusive_requested=1`, `exclusive_enabled=0`,
`acks_remaining=1`; cauza este coada recorderului inscrisa la broadcast fara
handler/ACK `SYS_USB_CONNECTED`, nu cardul. Versiunea payload-ului SD curent nu
a putut fi identificata din card.

v142-files-ack este candidatul storage curent. Reconstruieste
comportamentul acceptat v125 (UAC2 16-bit 44,1/48/88,2/96 kHz, PID `a4b6`, MPS
HS 52, grupare secventiala) si schimba numai lifecycle-ul recorder→Files:
START/STOP sunt serializate cu lock-ul Files, o comanda raced devine terminala,
un WAV activ este stop/drain/finalize/fsync/close inaintea ACK-ului exact, apoi
thread-ul nu acceseaza discul pana la disconnect. Testul focalizat, build-urile
normal/bootloader, verifierul complet, auditul ELF si comparatia celor 615
obiecte au trecut; doar `fiiox5_usb_ui.o` difera fata de reconstructia v125.
Primul review a gasit cursa stale-STARTING, corectata; rereview-ul independent a
dat SHIP, iar gate-ul final 42 fisiere/41 hash-uri a trecut. Artefactul este
imuabil la `artifacts/usb-mode-selector-v142-files-ack/`, cu hash X5
`23c201c5cd89f5fa5586521e5f67b039f8e445f4b8cc3dcfba09a02ad2ea6bb1`.
Primul run RAM-only dupa reset fizic a trecut ROM→DDR→hwstub, self-test-ul exact
la `0x80004000`, upload/readback complet si Dev `0525:a4aa`, dar preflight-ul
TF1 obligatoriu a returnat `det=0`, latch PF7 high, `init=0`, `init_rc=-2`, zero
blocuri si niciun mount. Conform contractului DAC/Files nu au fost deschise si
nu s-a folosit `sdprobe` ori scriere. Recovery-ul prompt a revenit `fee1:dead`,
iar stub-urile auditat/pre/post de 12.692 B sunt identice. Dupa confirmarea
utilizatorului ca TF1 a fost scos minimum trei secunde si reintrodus, run 2
autorizat explicit a trecut din nou recovery precheck, upload/readback complet
si Dev. De aceasta data initializarea, card-present normalizat `det=1` si
capacitatea exacta `122191872` au reusit, dar sector0 a esuat cu `rc=10` si nu
exista mount. Interpretarea vechiului review ca `det=1` ar insemna absent era
gresita; driverul publica unu pentru prezent. DAC/Files si orice scriere au fost
iar omise; recovery-ul a fost exact a doua oara. In run 3 autorizat, Dev a trecut
capacitate exacta, sector0 FAT32/`55aa` si mount. DAC idle `0525:a4b6` a
initializat recorderul, apoi DAC→Files `0525:a4af` a produs
`exclusive_requested=1`, `exclusive_enabled=1`, `acks_remaining=0`, capacitate
MSC exacta, sector0 FAT32/`55aa` read-only si LUN1 gol. Files→Dev a remontat
corect, iar al treilea recovery a fost exact. v142 este acceptat ingust pentru
lifecycle-ul Files cu recorder idle, MSC read-only/remount si recovery prompt.
Recording activ, writes, Windows native, soak si `fs-mkdir/fs-put` top-level
raman necalificate; ultimul apartine separat v143. Niciun byte FLAC cerut nu a
fost scris. Dupa cererea explicita a utilizatorului, exact v142 a devenit
payload-ul factory v5 construit/revizuit separat si copiat transactional pe
TF1; hash-ul complet post-reset este exact. Primul cold factory autorizat a
pornit autonom Files/Dev cu TF1 exact, a recuperat stub-ul complet si a pastrat
boot-ul stock dupa scoaterea cardului. Hardware-ul ruleaza acum stock normal,
cu TF1 scos. Detalii: `x5-research/v142-files-ack-analysis/`,
`x5-research/v142-files-ack-live/`, `x5-research/files-regression-2026-07-24/`,
`x5-research/sd-factory-rockbox-v5-deploy/` si
`x5-research/sd-factory-rockbox-v5-live/`.

`artifacts/usb-mode-selector-v144-files-exit/` este candidatul Files nou,
imuabil si offline-only (42 fisiere/41 hash-uri). Peste v142 schimba numai
inputul ecranului Files: foloseste evenimente X5 raw chiar daca setarea generica
HID este activa si accepta doar release exact Back sau centru pentru tranzitia
asincrona existenta spre Charging. Testele compilate/interleaving, regresia
v142, verifierul complet, auditurile ELF/NAND si review-urile au trecut. Un
control v142 din aceeasi zi are 615 obiecte comune si numai
`apps/gui/usb_screen.o` diferit; 126/126 obiecte bootloader sunt identice. v144
nu a fost lansat si nu este live-acceptat/autorizat. Iesirea poate salva
setarile dupa disconnect/remount, deci butoanele fizice, integritatea/remount-ul
TF1 si recovery-ul exact cer un run separat. v143 ramane rezervat pentru
mkdir/upload Dev; v144 nu include backlight, VBUS sau auto-poweroff.

`artifacts/usb-mode-selector-v145-power-presence/` este diagnosticul AXP192
offline-only, imuabil (58 fisiere/57 hash-uri), pregatit inaintea oricarui
shutdown automat. Refoloseste exact citirea serializata existenta a registrului
`0x00` si retine in RAM o cronologie bounded: eroare sau pattern necalificat =
UNKNOWN, bitul fizic ACIN/VBUS 7/5 = PRESENT, numai citirea reusita exacta
`00/01` = ABSENT. `pwrpresence` si `pwrsegments` sunt GET-uri CDC fara argument
si fara tranzactie PMIC noua. Valorile charger returnate, `usb_detect()`,
backlight-ul, timerul si politica de shutdown bazata pe acest diagnostic nu se
schimba. Testul exhaustiv da 62 UNKNOWN/2 ABSENT/192 PRESENT; verifierul si
review-urile au trecut. Fata de v144 difera numai `power-fiio_x5.o` si
`debug-fiio_x5.o` din 615 obiecte app, iar 126/126 boot sunt identice. v145 nu a
fost lansat/autorizat si nu accepta implicit Files v144. Valorile fizice dupa
unplug, reenumerarea si wait-ul I2C mostenit nebounded raman necunoscute; un run
Dev-only si orice implementare de 20 minute/poweroff cer porti separate. v146
este rezervat/neconstruit pentru un diagnostic separat de luminozitate stock:
`TDFR1=240`, un singur `TDHR1 22→114→22` cu stop/reset/restart si restaurare
exacta; `HAVE_BACKLIGHT`/fade-ul generic raman dezactivate.

## Actualizare Files v103-v106

Diagnosticul EP0 read-only `X5M1/X5M2` a localizat doua defecte in transportul
USB JZ4760, nu in SD sau exclusive-storage:

1. CBW-ul BOT de 31 bytes era primit intr-un transfer DMA mode-1 de 512 bytes
   si ramanea blocat in FIFO.
2. Raspunsurile bulk-IN DMA aliniate pierdeau primii patru bytes, inclusiv
   headerul INQUIRY si semnatura CSW.

v106 armeaza exact 31 bytes pentru CBW si foloseste PIO pentru endpoint-urile
bulk ale selectorului X5. DAC-ul izocron nu este schimbat. Rezultatul live:
113 CBW, 20 TEST UNIT READY, 2 READ CAPACITY(10), LUN0 prezent cu 122191872
sectoare de 512 bytes si device Linux `<BLOCK_DEVICE>`. LUN1 este slotul gol.

Detalii, hashes si contractul de recovery sunt in
`artifacts/usb-mode-selector-v106/README.md`.

## Repo si stare git

Repo:

```text
<LOCAL_PATH>
```

Commit de baza:

```text
c35271a3f060dc16e63786d5cf34510774910e39
```

Working tree-ul curent este sursa de adevar. Portul X5 contine fisiere
untracked, iar foarte multe fisiere tracked apar modificate numai din cauza
line endings. Nu curata repo-ul si nu face reset.

Pentru diferentele semantice foloseste:

```bash
git diff --ignore-space-at-eol --name-only
git diff --ignore-space-at-eol -- path/to/file
```

Un worktree curat pornit doar din HEAD nu contine portul complet curent.

## Concluzii SD verificate

Mapping hardware:

- drive 0 / TF1: MSC1, PD20..PD25, card detect PB24 active-low;
- drive 1 / TF2: MSC0, PE20..PE23 + PE28/PE29, detect PB26 active-low;
- PF7 este configurat de firmware-ul stock ca GPIO output si tinut high cat
  timp cel putin un slot SD este folosit.

Probe live anterioare au obtinut un raspuns CMD8 valid:

```text
08 00 00 01 aa 13
```

Au fost observate si CMD55/ACMD41 valide in contextul hardware cald. Asta
exclude un swap simplu de controller sau pini.

Firmware-ul stock 2.6, pe acelasi player si acelasi card:

- detecteaza cardul;
- citeste si reda fisiere;
- il exporta drept storage catre Windows.

Deci mediul FAT32, cardul, contactele slotului si calea de citire fizica sunt
bune.

Comparatia cu `sys.bin` stock a gasit etapa lipsa din Rockbox:

- startup-ul stock configureaza PF7;
- serviciile celor doua sloturi cer power-on printr-un helper comun;
- helperul scrie `0x80` in `GPIO_PXDATS(5)` la on si in
  `GPIO_PXDATC(5)` la ultimul off;
- nu exista caller audio, LCD sau USB pentru acel helper;
- Rockbox nu controla deloc PF7.

Baseline stock/controller:

- parent MSC 24 MHz;
- `MSCCDR=0x80000017` la PLL-ul mostenit de aproximativ 576 MHz;
- `CLKRT=7`, aproximativ 187.5 kHz la init;
- `LPM=1`;
- `RESTO=0xffff`;
- IRQ mask/clear inainte de comanda;
- `STRPCL=6` pentru start clock + operation.

v95 folosea 18 MHz / `MSCCDR=0x8000001f` si primea raspunsuri zero in context
rece. v96 a revenit offline la selectorul standard de 24 MHz, dar prima sa
lansare nu a re-enumerat si nu a produs o concluzie SD valida.

## Istoric: patchul v97 (finalizat si depasit)

Sectiunea de mai jos descrie handover-ul care a produs v97. Schimbarile au fost
ulterior build-uite, testate si validate; v106 este statusul curent.

1. `fiiox5_sd_power_on()` configureaza PF7 exact ca stock si il ridica high.
2. `sd_init()` face power-on o singura data, apoi asteapta 10 ms inainte de
   clock/pinmux/controller init.
3. Pinmux-ul initial foloseste grupurile complete:
   `PD=0x03f00000`, `PE=0x30f00000`.
4. Pentru FiiO X5, primul candidat foloseste PIO, nu vechea cale DMA marcata
   chiar in driver ca instabila.
5. Dev monitorul are comanda `sdpower`.
6. `x5-research/x5-control.py` accepta `sdpower`.

Fisiere atinse:

```text
firmware/target/mips/ingenic_jz47xx/ata-sd-jz4760.c
firmware/target/mips/ingenic_jz47xx/fiio_x5/ata-sd-target.h
firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c
x5-research/x5-control.py
```

Patchul aplicabil si verificat cu `git apply --reverse --check` este in repo:

```text
x5-research/patches/fiiox5-sd-power-v97.patch
```

O copie de staging este pastrata si pe host la:

```text
<WINDOWS_PATH>
```

## Istoric: pasii v97 (deja executati)

1. Verifica diff-ul celor patru fisiere si compileaza un director nou,
   `build/usb-mode-selector-v97`.
2. Ruleaza verifierul static si inspecteaza ELF-ul pentru ABI soft-float,
   entry `0x80004000`, simboluri nerezolvate si orice referinta NAND
   program/erase.
3. Creeaza `artifacts/usb-mode-selector-v97/` cu ELF, X5, ZIP, hashes, diff si
   README cu contractul testului.
4. Porneste ROM -> DDR -> hwstub folosind `x5_session.py`.
5. Parcheaza recovery hwstub la `0x82000000` si lanseaza v97 doar din RAM.
6. Cand apare Dev `0525:a4aa`, ruleaza in aceasta ordine:

```bash
sudo python3 x5-research/x5-control.py ping
sudo python3 x5-research/x5-control.py sdpower
sudo python3 x5-research/x5-control.py sdstate
sudo python3 x5-research/x5-control.py storage
sudo python3 x5-research/x5-control.py sector0
sudo python3 x5-research/x5-control.py fs-info
```

7. Salveaza outputurile in README-ul v97.
8. Revino in hwstub cu comanda Dev `hwstub` dupa test.

Interpretare:

- PF7 trebuie sa aiba `FUN=0`, `SEL=0`, `DIR bit7=1`, `DAT bit7=1` si
  `PIN bit7=1`.
- PB24/PB26 arata ce slot are cardul prezent, active-low.
- Daca CMD8/CMD55 devin valide, PF7 era etapa lipsa.
- Daca init trece dar sector0 esueaza, ramane o problema PIO/data path.
- Daca PF7 este high dar CMD8 ramane zero, nu mai schimba parserul aleator;
  compara PMIC/rail si secventa stock inainte de urmatorul build.

## USB si operatii in afara WSL

Identitati folosite:

```text
601a:4760  JZ4760 USB ROM boot
fee1:dead  Rockbox hwstub
0525:a4aa  Rockbox Dev
0525:a4a9  Rockbox DAC
```

Din WSL, executabilul Windows usbipd este:

```text
/mnt/c/Program Files/usbipd-win/usbipd.exe
```

Inventar host si guest:

```bash
"/mnt/c/Program Files/usbipd-win/usbipd.exe" list
lsusb
```

Attach din WSL, pentru un BUSID deja shared:

```bash
"/mnt/c/Program Files/usbipd-win/usbipd.exe" attach --wsl Ubuntu-24.04 --busid BUSID
```

Detach, pentru a reda device-ul inapoi Windows-ului:

```bash
"/mnt/c/Program Files/usbipd-win/usbipd.exe" detach --busid BUSID
```

`x5_session.py` automatizeaza detectia BUSID, attach-ul ROM/hwstub si
re-enumerarea. Ruleaza-l ca root:

```bash
sudo python3 x5-research/x5_session.py self-test
sudo python3 x5-research/x5_session.py rockbox path/to/rockbox.x5
```

Daca `sudo` cere parola intr-o sesiune Codex non-interactiva, utilizatorul
trebuie sa ruleze o data `sudo -v` intr-un terminal WSL.

`usbipd bind --busid BUSID` necesita Windows Administrator/UAC si trebuie
rulat dintr-un PowerShell elevat. Identitatile curente sunt deja persisted /
shared; nu rebinda si nu instala drivere cu Zadig fara o dovada ca este
necesar.

Pentru test DAC sau storage in Windows, device-ul trebuie detasat din WSL.
Pentru Dev monitor, trebuie atasat WSL-ului.

## Recovery si siguranta

Gest ROM boot confirmat: USB conectat, tine apasat butonul din coltul
stanga-jos in timpul resetului.

Runbook complet:

```text
x5-research/LIVE_BRINGUP.md
```

Reguli obligatorii:

- doar payloaduri RAM-only;
- recovery hwstub parcat in SDRAM/TCSM inainte de Rockbox experimental;
- niciun NAND program, erase sau flash;
- nu rula `git reset --hard`, `git clean`, checkout distructiv sau formatare;
- nu suprascrie artifactele cunoscute stabile;
- nu interpreta lipsa USB ca dovada SD fara trace/recovery;
- schimba o singura ipoteza hardware principala per candidat.

## Documente de citit

Ordine recomandata:

1. `AGENTS.md`
2. `SUMAR.md`
3. `X5_PROJECT.md`
4. `x5-research/LIVE_BRINGUP.md`
5. `x5-research/BUILD.md`
6. `FIIO_X5_SD_ROOT_CAUSE_AUDIT.md` din workspace-ul host, daca este nevoie
   de auditul complet al firmware-ului stock.
