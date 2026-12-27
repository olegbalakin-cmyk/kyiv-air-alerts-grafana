# Незалежна перевірка 01.09–17.12.2026

Лише дослідження. PROMOTE=OFF. Остання доба відкрита. Часткове покриття всіх 92 комбінацій. Пошук за назвою міста, місяцем, атакою, смертю в лікарні. Видача включає матеріали інших дат і районів. Повного поденного реєстру немає.

## Події для зіставлення

|Ключ|Зміна до PR|Доказ та межі|
|---|---:|---|
|kyiv/2026-10-02/darnytskyi-flat|1|[Поліція 02.10](https://kyiv.npu.gov.ua/news/zahynula-zhinka-shche-dvoie-osib-poraneno-politsiia-dokumentuie-naslidky-vluchannia-udarnoho-bpla-u-bahatopoverkhivku-v-darnytskomu-raioni-kyieva). Удар БпЛА по багатоповерхівці, 24-річна мешканка в квартирі. Двоє поранених окремо.|
|kyiv/2026-10-22/dniprovskyi-private|1|[Поліція](https://kyiv.npu.gov.ua/news/odna-liudyna-zahynula-22-postrazhdaly-sered-nykh-semero-ditei-politsiia-dokumentuie-naslidky-rosiiskoho-udaru-po-kyievu), [хроніка](https://suspilne.media/kyiv/1433633-poskodzenij-pivdennij-mist-pozezi-ta-rujnuvanna-u-kilkoh-rajonah-rosia-atakuvala-kiiv-balistikou-zaginula-ludina/?anchor=live_1792648280). Балістика в ніч 21–22. Загинув 48-річний чоловік у приватному секторі. 22.10 за хронікою, точний час влучання не встановлено. У #304 21.10 інша зброя, багатоповерхівка у Святошинському, двоє.|
|kyiv/2026-12-15/obolon-stop|7|[Поліція 16.12](https://npu.gov.ua/news/unaslidok-rosiiskoi-ataky-v-obolonskomu-raioni-zahynuly-semero-liudei-shche-20-postrazhdaly-politsiia-kyieva). Вечір попередньої доби, балістика, семеро мешканців на зупинці та дорозі. Вже відомі власнику, використати один раз.|

## Розрахунок

База site-prod, master_20cities_monthly_wide.csv, три серії cities, baseline_monthly.csv Києва і revisions.csv. Суми 3 + 1 за 20.09. Стовпці місяців містять лише добавки #303–305. Нулі означають відсутність добавок або записаний базовий нуль. Останній стовпець є арифметичною сумою за умови прийняття всіх попередніх записів. Він не засвідчує незалежної перевірки кожної смерті.

|Місто|База|09|10|11|12|Відомі 15.12|Нові 10|Сума|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Львів|0|0|0|2|0|0|0|2|
|Луцьк|0|0|6|0|0|0|0|6|
|Рівне|0|0|1|0|1|0|0|2|
|Тернопіль|0|0|0|0|0|0|0|0|
|Хмельницький|1|0|3|0|0|0|0|4|
|Івано-Франківськ|0|0|1|0|0|0|0|1|
|Чернівці|0|0|0|0|0|0|0|0|
|Ужгород|0|0|0|0|0|0|0|0|
|Севастополь|2|0|0|0|0|0|0|2|
|Київ|18|15|21|6|19|7|2|88|
|Чернігів|0|0|3|4|1|0|0|8|
|Суми|4|2|2|1|0|0|0|9|
|Житомир|0|0|0|0|0|0|0|0|
|Черкаси|0|0|0|0|0|0|0|0|
|Полтава|0|0|1|0|0|0|0|1|
|Вінниця|0|0|0|1|0|0|0|1|
|Харків|1|0|5|2|3|0|0|11|
|Дніпро|7|0|0|3|2|0|0|12|
|Запоріжжя|4|1|23|6|32|0|0|66|
|Херсон|12|0|3|0|1|0|0|16|
|Миколаїв|4|0|1|0|0|0|0|5|
|Одеса|3|0|0|3|0|0|0|6|
|Кропивницький|0|0|3|0|3|0|0|6|
|Разом|56|18|73|28|62|7|2|246|

Перевірено 65 різних пар місто–дата у пакетах, 14 + 76 + 91 = 181. Три дати Києва відсутні серед цих пар. Місячна база не дає ідентифікувати кожну особу. У #303 десять уже досліджені в #236. У #304 та #305 однакові шляхи revisions.csv і README.md. Зберігати окремо, об’єднувати за подіями.

- [#303](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/tree/013a40cebb2ff1fb0ae0382ad1e1d9160aa4f64d/research/casualty_nine_20261217)
- [#304](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/tree/64fc9d4ba501e12629447c2148bc5d59e44cfd4c/research/casualty_seven_20261217)
- [#305](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/tree/ab898121b82d1a3df5689e24d70bd9ac44fcf4b2/research/casualty_seven_20261217)

## Уточнення без додаткового зарахування

- Херсон 08.12. [Поліція](https://npu.gov.ua/news/politsiia-fiksuie-naslidky-rosiiskykh-obstriliv-khersonshchyny-odna-liudyna-zahynula-ta-shistokh-poraneno-poshkodzheno-zhytlovi-budynky-i-likarniu) розділяє Shahed по інфраструктурі та наступний FPV по промзоні, де загинув охоронець 52 років. [Раннє повідомлення](https://www.pravda.com.ua/news/2026/12/08/8066571/) відносить смерть до Shahed. У #305 зберегти одну смерть, уточнити засіб до FPV за поліцією, залишити старий ключ як псевдонім. Інший 52-річний в авто поранений.
- Київ 02.10. [Укрінформ](https://www.ukrinform.ua/rubric-regions/4171109-u-likarni-pomer-postrazdalij-cerez-rosijsku-ataku-na-kiiv-2-zovtna.html) передає слова речниці про смерть 33-річного постраждалого. За підтвердження збільшити підсумок події з 1 до 2. 10.10 [Суспільне](https://suspilne.media/kyiv/1445197-u-kiivskij-likarni-pomerla-zinka-aka-bula-travmovana-vnaslidok-obstrilu-rf-10-zovtna/) повідомляє про смерть 66-річної жінки. [КМВА](https://t.me/VA_Kyiv/22404) повертає лише віджет. Другого незалежного походження не встановлено.
- #303 review.json. Хмельницький 05.09 та Севастополь 07.09 збігаються з базою за кількістю, можливий перетин. Івано-Франківськ 11.10 військові, додаткова жертва Рівненського району 05.12 поза підтвердженими межами, Тернопіль за 2025, Чернівці 01.11 та Рівне 13.11 поранення.
- #304 hold.json. Суми 09.09 брати пізніших двох замість трьох для звірки, разом з лікарняною смертю 16.09 можливий збіг із трьома в базі. Київ 25.09 два перекази мера, 02.12 розбіжність 9/10. Вінниця 08.12 немає точної адреси, Черкаси 01.12 пожежа без доведеного зв’язку.
- #305 held.json. Харків 16.12 [четверте тіло](https://www.ukrinform.ua/rubric-regions/4196105-kilkist-zagiblih-u-harkovi-zrosla-do-cotiroh.html) після розбору завалів, [ОВА](https://t.me/synegubov/28729) лише віджет. Дніпро 12.10 неясний засіб, 20.10 склади у передмісті включно з пізнішою смертю, 22.11 [спільне зведення](https://npu.gov.ua/news/na-dnipropetrovshchyni-znovu-postrazhdaly-liudy-cherez-rosiiski-obstrily-zahynula-zhinka-slidchi-viddilen-politsii-pratsiuiut-na-mistsiakh). Запоріжжя 13 та 17.11 змішані засоби, немає прив’язки жертв до повітряної зброї. Херсон 17.09 межа бази, 23.10 невизначені місце та засіб, 16.11 [працівник водоканалу](https://suspilne.media/kherson/1453932-cerez-ataku-drona-rf-zaginuv-pracivnik-hersonskogo-vodokanalu-oleksandr-soroka/) без незалежно встановленого місця удару.
- [ООН за жовтень](https://ukraine.ohchr.org/en/Protection-of-Civilians-in-Armed-Conflict-October-2026) дає 25 для Києва проти 21 + 2. [Радіо Свобода](https://www.radiosvoboda.org/a/kyyiv-osin-2026-fotoreportazh-radio-svoboda/33912753.html) за листопад наводить щонайменше 11 проти 6. Розриви не переносяться в реєстр. [Тижневе зведення Харківщини](https://suspilne.media/kharkiv/1408310-sonajmense-17-zagiblih-ta-ponad-50-postrazdalih-naslidki-rosijskih-udariv-po-harkivsini-za-tizden-statistika/) охоплює й інші населені пункти.

## Журнал пошуку

Посилання на перший результат кожного запиту для перевірки релевантності. Це не докази нульових втрат. Частина результатів стосується області, інших років чи військових.

- Львів [9](https://t.me/s/lvivych_news?before=42975) [10](https://zahid.espreso.tv/novyny-lviv-budinok-likarya-pershogo-medobednannya-lvova-zgoriv-pislya-ataki-drona-medik-uryatuvavsya-cherez-vikno) [11](https://loda.gov.ua/news/183269) [12](https://vmisti.lviv.ua/incidents)
- Луцьк [9](https://www.volyn.com.ua/news/312724-u-lutsku-ulamky-shakheda-vpaly-na-terytorii-pryvatnoho-pidpryiemstva) [10](https://www.volynnews.com/news/all/u-lutsku-zavershyly-poshukovo-riatuvalni-roboty-na-mistsi-rosiyskoho-udaru-pravookhorontsi-vidkryly-kryminalne-provadzhennia/) [11](https://patrolpolice.gov.ua/2026/10/14/u-lutsku-shestero-zagyblyh-ta-desyatky-postrazhdalyh-sered-yakyh-dytyna-pislya-vorozhoyi-ataky-bpla/) [12](https://interfax.com.ua/news/general/1219991.html)
- Рівне [9](https://suspilne.media/rivne/1429617-zaginula-ludina-cerez-ataku-rf-na-rivne-16-zovtna/) [10](https://rv.npu.gov.ua/news/na-rivnenshchyni-vnaslidok-vorozhoi-ataky-zahynuv-cholovik-shche-dvoie-liudei-travmovani) [11](https://www.radiosvoboda.org/a/news-rivne-vinnytsia-ataka/33897797.html) [12](https://rv.npu.gov.ua/news/na-rivnenshchyni-vnaslidok-vorozhoi-ataky-zahynuly-dvoie-liudei-shche-dvoie-travmovani)
- Тернопіль [9](https://armyinform.com.ua/2026/09/13/vorog-atakuvav-ternopilsku-oblast-udarnymy-bpla/) [10](https://tp.npu.gov.ua/news/ternopilski-politseiski-dokumentuiut-naslidky-vorozhoi-ataky) [11](https://soroka.ternopil.ua/viina/item/51321-na-ternopilshchyni-poproshchalysia-iz-34richnym-zakhysnykom-vitaliiem-iakyi-pomer-vid-poranen-pislia-udaru-vorozhoho-drona) [12](https://teren.in.ua/news/ataka/?st=100)
- Хмельницький [9](https://www.aktualno.km.ua/news/podillya/news-khmelnitskiy/poranenij-pid-chas-ataki-5-veresnya-xmelnichanin-pomer-u-likarni/) [10](https://suspilne.media/khmelnytskiy/1434043-pomerla-zinka-aka-otrimala-travmi-vnaslidok-vibuhu-u-hmelnickomu-19-zovtna/) [11](https://www.youtube.com/watch?v=4MQ4v_DTDf4) [12](https://zaxid.net/na_hmelnichchini_vnaslidok_rosiyskoyi_ataki_zaginula_zhinka_n1651604)
- Івано-Франківськ [9](https://suspilne.media/ivano-frankivsk/1402344-55-ricnogo-poranenogo-vnaslidok-ataki-rf-po-ivano-frankivsku-prooperuvali/) [10](https://suspilne.media/ivano-frankivsk/1424949-dvi-ludini-zaginuli-vnaslidok-ataki-rf-po-ivano-frankivsku/) [11](https://www.ukrinform.ua/rubric-regions/4173338-na-frankivsini-cerez-ataku-rosijskogo-drona-zaginuli-dvoe-ludej-e-postrazdalij.html) [12](https://suspilne.media/ivano-frankivsk/1464798-odna-ludina-poranena-vnaslidok-ataki-dronom-po-ivano-frankivsini/)
- Чернівці [9](https://t.me/s/chernivetskaODA/14431) [10](https://t.me/s/chernivetskaODA/14431) [11](https://t.me/s/chernivetskaODA/14431) [12](https://chernivtsy.cv.ua/ydari-po-torgovelnih-logistichnih-ta-energetichnih-ob-iektah-podrobici-naibilshoi-ataki-na-bykoviny-za-chas-povnomasshtabnoi-viini/)
- Ужгород [9](https://ivms.mil.gov.ua/wp-content/uploads/2026/10/dovidka-22.09-30.09.2026-1-1.pdf#page=146) [10](https://ukraine.ohchr.org/sites/default/files/2026-11/Ukraine%20-%20protection%20of%20civilians%20in%20armed%20conflict%20%28October%29_UKR.pdf#page=2) [11](https://img.20minut.ua/uploads/pdf/0042/69/9ff2fb29acdb3ed4d1bd20ee0fbfe603e61b898d.pdf#page=6) [12](https://suspilne.media/archive/2026/12/9/)
- Севастополь [9](https://www.kommersant.ru/doc/8937831) [10](https://www.kommersant.ru/doc/8937831) [11](https://www.kommersant.ru/doc/8937831) [12](https://www.radiosvoboda.org/a/rosiya-ukrayina-zahroza-viyny/31703318/lbl0lbi476656.html)
- Київ [9](https://www.pravda.com.ua/news/2026/09/15/8053481/) [10](https://suspilne.media/kyiv/1445197-u-kiivskij-likarni-pomerla-zinka-aka-bula-travmovana-vnaslidok-obstrilu-rf-10-zovtna/) [11](https://www.pravda.com.ua/news/2026/09/15/8053481/) [12](https://suspilne.media/kyiv/1460026-u-svatosinskomu-rajoni-kieva-ulamki-vlucili-u-zitlovij-budinok-cetvero-ludej-postrazdali/)
- Чернігів [9](https://www.pravda.com.ua/news/2026/11/27/8064927/) [10](https://suspilne.media/chernihiv/1454545-cerez-rosijski-ataki-u-zovtni-na-cernigivsini-zaginuli-26-ludej-sered-nih-semero-ditej/) [11](https://www.pravda.com.ua/news/2026/11/27/8064927/) [12](https://www.ukrinform.ua/rubric-regions/4189212-udar-po-cernigovu-v-likarni-pomer-colovik-akij-postrazdav-vid-ataki-rosijskih-droniv.html)
- Суми [9](https://npu.gov.ua/news/vnaslidok-vorozhykh-atak-na-sumshchyni-ie-zahybli-ta-poraneni-politsiia-dokumentuie-naslidky) [10](https://www.pravda.com.ua/news/2026/10/17/8058543/) [11](https://www.dancor.sumy.ua/articles/community/601905) [12](https://suspilne.media/sumy/1466031-na-sumsini-zaginuli-troe-ludej-sered-akih-ditina/)
- Житомир [9](https://suspilne.media/zhytomyr/1401982-rosijski-vijska-atakuvali-dronami-azs-na-zitomirsini-e-zagibli/) [10](https://suspilne.media/zhytomyr/1419917-mi-svidenko-odaglisa-vzali-tvarin-i-vijsli-na-vulicu-ziteli-berdiceva-rozpovili-pro-naslidki-ataki/) [11](https://suspilne.media/zhytomyr/1456687-unoci-vijska-rf-vdarili-po-zitomirsini-poskodzeni-budinki-obekti-energetiki-ta-nova-posta/) [12](https://suspilne.media/zhytomyr/1382876-armia-rf-atakuvala-zitomir-reaktivnimi-dronami-vlucanna-u-budivlu-upravlinna-policii-oblasti/)
- Черкаси [9](https://suspilne.media/amp/cherkasy/1397990-na-cerkasini-pid-cas-povitranoi-trivogi-lunali-vibuhi-so-vidomo-pro-ataku/) [10](https://zmina.info/news/rosiya-atakuvala-ukrayinu-dronamy-na-cherkashhyni-j-odeshhyni-ye-postrazhdali-u-kyyevi-ta-na-zahodi-krayiny-spalahnuly-pozhezhi/) [11](https://antenna.com.ua/archives/67406) [12](https://ck-oda.gov.ua/novyny-cherkaskoyi-oblasti/igor-taburecz-pro-sytuacziyu-v-oblasti-11-grudnya/)
- Полтава [9](https://t.me/s/suspilnepoltava?before=20040) [10](https://interfax.com.ua/news/general/1221971.html) [11](https://dumka.poltava.ua/povidomyly-pro-stan-poranenykh-pid-chas-obstrilu-poltavy/) [12](https://poltava.cc/pislya-ataky-drona-u-poltavi-v-likarnyah-zalyshayutsya-dvoye-poranenyh/)
- Вінниця [9](https://www.pravda.com.ua/news/2026/09/02/8051601/) [10](https://lb.ua/society/2026/10/25/776054_vinnitsi_vnaslidok_nichnoyi.html) [11](https://www.radiosvoboda.org/a/news-koziatyn-udar-rf-zahybli-poraneni-dity/33888408.html) [12](https://www.radiosvoboda.org/a/news-vinnytsia-ataka/33915627.html)
- Харків [9](https://suspilne.media/kharkiv/1398722-udar-po-civilnomu-avto-poblizu-pidlimana-na-harkivsini-zaginuv-colovik-postrazdala-zinka/) [10](https://suspilne.media/kharkiv/1419493-14-zagiblih-ta-160-postrazdalih-naslidki-rosijskih-udariv-po-harkivsini-za-tizden-statistika/) [11](https://suspilne.media/kharkiv/1448123-patero-zaginuli-vnaslidok-udariv-rf-se-dvoe-pidirvalisa-na-vnp-naslidki-bojovih-dij-na-harkivsini-za-9-15-listopada/) [12](https://www.ukrinform.ua/rubric-regions/4195946-u-harkovi-kilkist-zagiblih-unaslidok-rosijskih-udariv-zrosla-do-troh-25-postrazdalih.html)
- Дніпро [9](https://dp.npu.gov.ua/news/politsiia-dokumentuie-naslidky-vorozhykh-atak-na-dnipropetrovshchynu-ie-zahybli-ta-postrazhdali) [10](https://dp.npu.gov.ua/news/okupanty-atakuvaly-dnipropetrovshchynu-ie-zahybli-liudy-na-mistsiakh-udariv-pratsiuiut-slidchi) [11](https://news.dneprcity.net/dnepr-news/vtrativ-prave-oko-ta-pidklyuchenij-do-aparata-shvl-u-yakomu-stani-postrazhdali-pislya-ataki-na-dnipro/) [12](https://www.radiosvoboda.org/a/news-ataka-rf-dnipropetrovshchyna-postrazhdali-zahybli/33919715.html)
- Запоріжжя [9](https://www.pravda.com.ua/news/2026/09/12/8053044/) [10](https://suspilne.media/zaporizhzhia/1427305-vijskovi-rf-atakuvali-zaporizza-14-zovtna-so-vidomo/) [11](https://suspilne.media/zaporizhzhia/1442305-rosiani-atakuvali-zaporizza-1-listopada-so-vidomo/) [12](https://docs.rferl.org/uk-ua/2026/12/15/pdf/33920474/27b10cce783a4cedb8a7f4735a243939.pdf#page=1)
- Херсон [9](https://hr.npu.gov.ua/news/dvoie-zahyblykh-ta-15-poranenykh-sered-iakykh-troie-medychnykh-pratsivnykiv-politseiski-prodovzhuiut-fiksuvaty-voienni-zlochyny-armii-rf-na-khersonshchyni) [10](https://khoda.gov.ua/news/uchora-rosiiskyi-dron-atakuvav-marshrutku-u-tsentralnomu-raioni-khersona) [11](https://suspilne.media/kherson/1442839-druga-dronova-ataka-za-sim-dniv-direktor-hersonskogo-medzakladu-pro-naslidki-rosijskogo-udaru/) [12](https://khvl.info/news/u-hersoni-rosijskyj-dron-poranyv-medsestru/)
- Миколаїв [9](https://www.radiosvoboda.org/a/news-mykolajiv-ataka-rf-zahybla-poraneni/33851046.html/) [10](https://ivms.mil.gov.ua/wp-content/uploads/2026/11/dovidka-15.10-21.10.2026.pdf#page=170) [11](https://docs.rferl.org/uk-ua/2026/11/17/pdf/33900110/bea3c666c3ee4c5e82c2d7bf100c36f9.pdf#page=1) [12](https://oga.mk.ua/iak-bahnylo-dim-vogon-pro-ataky-na-mikolayiv-rozpovili-jiteli-jitlovogo-sektory-de-stavsia-ydar/)
- Одеса [9](https://www.pravda.com.ua/news/2026/09/12/8053159/) [10](https://ivms.mil.gov.ua/wp-content/uploads/2026/11/dovidka-22.10-31.10.2026.pdf#page=167) [11](https://www.unian.ua/war/udar-po-odesi-vnaslidok-ataki-reaktivnih-droniv-zaginuv-cholovik-novini-odesi-amp-13572333.html) [12](https://www.radiosvoboda.org/a/news-armiia-rf-ataka-odeshchyna-zahybli/33912151.html/)
- Кропивницький [9](https://suspilne.media/kropyvnytskiy/1401522-u-kropivnickomu-prolunav-vibuhu-vluckannya-v-park/) [10](https://suspilne.media/kropyvnytskiy/1419549-droni-ataka-u-kropivnickomu-bulo-cuti-zvuk-vibuhu/) [11](https://www.ukrinform.ua/rubric-regions/4184813-u-kropivnickomu-rosijskij-dron-pociliv-u-zitlovij-budinok.html) [12](https://suspilne.media/kropyvnytskiy/1466250-o-drugij-noci-zrozumila-so-nihto-ne-vihodit-na-zvazok-u-kropivnickomu-vnaslidok-dronovoi-ataki-zaginula-sima/)
