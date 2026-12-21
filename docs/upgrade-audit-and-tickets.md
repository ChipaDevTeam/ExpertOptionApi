# EO2 Upgrade Audit ও প্রস্তাবিত Tickets

**রিপোর্টের ধরন:** read-only অডিটের সমন্বিত প্রতিবেদন ও বাস্তবায়ন পরিকল্পনা
**পর্যালোচিত feature HEAD:** `9f938ba8cbc6e344a2f3c67d4cf8790026d50307`
**Feature branch:** `manus/signal-only-assistant`
**তুলনীয় GitHub master ZIP:** SHA-256 `fd08d77fa0bdd1ae18b66d015724eb814815b19a341c106af10caf186912bb8b`; root `EO2-master`; baseline commit `24f539cc75e067921dde38ac2333d29ce04213ed`
**প্রতিবেদন-সীমা:** নিচের দশটি ticket অডিট-প্রস্তাব, অনুমোদিত implementation নয়। এই কাজের অংশ হিসেবে source পরিবর্তন বা live trading করা হয়নি।

## সমন্বিত সিদ্ধান্ত

Feature branch-এ signal-only assistant, metadata bridge, Coinbase public spot candle adapter, Android capture scaffold এবং test/docs অবকাঠামো আছে। Android capture কেবল frame metadata পাঠায়—chart pixel/OCR/asset শনাক্ত করে না। Bridge সফল feed পেলেও canonical `WAIT` দেয়; ব্যর্থ feed-এও `WAIT`/unavailable দেয়। Confidence অনির্ধারিত (`null`/not calibrated); কোনো নির্ভরযোগ্য prediction accuracy বা profitability প্রমাণ নেই। Engine-এর CALL/PUT হলো শর্তযুক্ত heuristic candidate মাত্র, active bridge তা দমন করে। কোনো API, test, UI বা ভবিষ্যৎ কাজ যেন এটিকে আর্থিক পরামর্শ, প্রস্তুত prediction বা trade authorization হিসেবে উপস্থাপন না করে। **কোনো live order/trade path যোগ করা যাবে না।**

Firebase/FCM সংযুক্ত নয়। Performance dashboard, prediction expiry/settlement, নির্ভরযোগ্য accuracy aggregation এবং supported historical backtest-ও নেই। Legacy `train.py`/`env.py`-কে কার্যকর বা validated predictor/backtester বলা যাবে না। Secret বা Firebase credential কোনো report, source, Git history, log বা APK-তে প্রকাশ/commit করা যাবে না। অডিটে historical token-সদৃশ heuristic path-এর কথা আছে, কিন্তু কোনো value প্রকাশ বা live credential নিশ্চিত করা হয়নি; তা পৃথক secret review-এর বিষয়।

## Provenance, যাচাই ও সীমা

- ZIP ও feature-এর পুনর্গণিত তুলনা: ZIP-এ ৬৪ file; feature branch-এ ৮৯ tracked file। ৪৪ shared path-এর ২৩টি একই, ২১টি content-এ ভিন্ন। ZIP-only ২০টি path সবই `__pycache__`/`.pyc`; feature-only ৪৫টি path। Bytecode কোনো কাজে পুনর্ব্যবহার করা হয়নি।
- ZIP master-কে feature branch-এর সমতুল্য বলা যাবে না। ZIP-এ `signal_assistant/`, `android/`, `tests/` ও সংশ্লিষ্ট feature docs নেই। বিপরীতে feature-only assistant/Android/test implementation ZIP-এ আছে বলে দাবি করা যাবে না। Shared legacy code-ও সব ক্ষেত্রে সমান নয়; কিছু ZIP legacy path-এ network/order-সংক্রান্ত আচরণ আছে, তাই feature-এর reviewed fail-closed boundary ছাড়া সেটি পুনর্ব্যবহার নিরাপদ ধরে নেওয়া যাবে না।
- Feature venv-এ নির্দিষ্ট অডিটগুলো `9f938ba…` HEAD-এ offline Python suite `66 passed` চালিয়েছে; একটি targeted suite `46 passed`, journal suite `8 passed`, এবং Android contract unittest `4 passed`। এগুলো software test, CI, Android runtime বা market performance-এর প্রমাণ নয়। System Python-এ pytest অনুপস্থিত। পৃথক T1 অডিট নিজে test চালায়নি—তার বক্তব্যকে ফলের সঙ্গে গুলিয়ে ফেলা হয়নি।
- Android build/device verification সম্পন্ন হয়নি: স্থানীয় Gradle, Android SDK/ADB ও wrapper অনুপস্থিত; CI configuration থাকা মানে নির্দিষ্ট commit-এর workflow সফল হওয়া নয়। `docs/testing-report.md`-এর পুরোনো ফল অন্য commit (`87d340…`)-এর, বর্তমান HEAD-এর ফল হিসেবে ব্যবহার করা যাবে না।
- Coinbase spot candles ExpertOption, OTC বা Android-এ দেখা chart-এর সমতুল্য—এমন mapping প্রমাণিত নয়। কোনো live Coinbase/Gemini/Firebase/broker call এই অডিটে করা হয়নি। অডিটের কিছু প্রস্তাব সম্ভাব্য পরিবর্তন, বর্তমান অবস্থা নয়।

## Ticket T1 — বর্তমান HEAD-এর যাচাই ও provenance নথি

**Priority:** P1—release/provenance gate.

**সমস্যা ও প্রমাণ:** সর্বশেষ `docs/testing-report.md` বর্তমান HEAD নয়, পুরোনো commit-এর ফল দেখায়। ZIP-এ feature assistant/Android/tests নেই। T1 অডিটে নিজে tests চালানো হয়নি; অন্য অডিটে বর্তমান feature venv থেকে ৬৬টি Python test pass হয়েছে, কিন্তু তা CI/Android verification নয়। Upstream legacy modules-এর পূর্ণ safety inventoryও হয়নি।

**কাজ:** source আচরণ না বদলে clean exact HEAD-এ offline test, compile এবং sdist check চালিয়ে পৃথক ফল, commit SHA, unavailable/failing checks ও সীমা রিপোর্টে নথিভুক্ত করা। README/installation-এ supported launch/runtime boundary কেবল review-পরবর্তী documentation task; ZIP-কে feature build হিসেবে চিহ্নিত নয়।

**ঠিক ফাইল:** `docs/testing-report.md` (প্রস্তাবিত প্রথম পরিবর্তন); আলাদা অনুমোদন পেলে `README.md`, `docs/installation.md`।

**পরীক্ষা:** `python -m pytest -q`; `python -m compileall -q signal_assistant tests ExpertOptionAPI`; `python -m build --sdist`; archive-এ উভয় Python package আছে কিনা পরীক্ষা। প্রযোজ্য Android পরিবর্তনে `gradle -p android testDebugUnitTest assembleDebug` এবং আলাদা device lifecycle যাচাই।

**পরিমাপযোগ্য যাচাই:** report exact HEAD উল্লেখ করবে; প্রতিটি কমান্ডের pass/fail/unavailable ফল আলাদা; Android, device ও CI না চললে `unverified`; পুরোনো test result বর্তমান বলে দেখানো হবে না। Clean tree ও কোনো network/order call ছাড়া baseline সংরক্ষিত থাকবে।

**ঝুঁকি/সীমা:** পুরোনো report থেকে বর্তমান compliance প্রমাণ হয় না। Upstream-এর সব retained internal legacy path এই সীমিত ticket-এ সম্পূর্ণ audited হবে না। `train.py` assistant launch command নয়; চালালে module-level training side effects/dependency লাগতে পারে।

## Ticket T2 — Market-feed parsing ও validity শক্ত করা

**Priority:** P1—malformed data যেন fresh/complete হিসেবে গ্রহণ না হয়।

**সমস্যা ও প্রমাণ:** `signal_assistant/market_feed.py`-এ `int(start)` ও `float(price)` করার আগে strict type check নেই। অডিটে fractional timestamp truncate এবং Boolean price `1.0`-এ coercion হতে দেখা গেছে; ফল snapshot-কে fresh/complete দেখাতে পারে। Candle interval alignment নির্দিষ্টভাবে যাচাই হয় না। `/v1/market-data` stale/incomplete snapshot-এও HTTP 200 ও `status="ok"` দেয়—শুধু flag দেখেই consumer ভুল করতে পারে।

**কাজ:** Boolean/fractional/non-finite field conversion-এর আগে reject; supported timestamp representation এবং interval-boundary alignment enforce; duplicate/invalid OHLC, malformed JSON, oversized body এবং network/status failures-এ fail closed। Snapshot unusable হলে endpoint status দ্ব্যর্থহীনভাবে unusable করবে; candle interpolate নয়, bridge canonical WAIT অপরিবর্তিত।

**ঠিক ফাইল:** `signal_assistant/market_feed.py`, `signal_assistant/bridge.py`, `tests/test_market_feed.py`, `tests/test_bridge.py`, `docs/market-data-provider.md`।

**পরীক্ষা:** fractional/non-integer/off-boundary timestamp, Boolean price, duplicate timestamp, invalid OHLC, bad JSON, oversize response, timeout/URLError/non-2xx, gap/stale; সব ৯টি timeframe-এর granularity ও seconds mapping; bridge stale/incomplete/error response।

**পরিমাপযোগ্য যাচাই:** invalid field থেকে কখনো `fresh=True` ও `complete=True` usable snapshot তৈরি হবে না; stale/incomplete status-কে valid বলে ভুল বোঝা যাবে না; unusable inputs directional result, confidence বা interpolated candle দেবে না। Focused feed/bridge ও পূর্ণ suite pass করবে।

**ঝুঁকি/সীমা:** Coinbase REST spot feed tick-level realtime নয়, broker/OTC quote নয়, এবং product-to-chart mapping নেই। কোনো live provider availability বা rate-limit দাবি করা যাবে না।

## Ticket T3 — Signal/model ও provider no-fabrication gate

**Priority:** P1—calibrated prediction দাবি নিষিদ্ধ; engine trust boundary P2.

**সমস্যা ও প্রমাণ:** Active bridge WAIT/null-confidence হলেও caller validated/readable/fresh বলে input দিলে `SignalEngine` heuristic CALL/PUT candidate দিতে পারে। Engine boolean `data_fresh`-এ বিশ্বাস করে; timestamp syntax যাচাই করলেও age নিজে মাপে না। Trained model artifact, model registry, evaluation/calibration report নেই। Legacy `train.py`/`env.py`-তে reset/state ও observation contract ত্রুটি আছে; Gemini কেবল optional explanation provider, prediction নয়।

**কাজ:** bridge-কে canonical WAIT/null-confidence-এ রাখুন; Gemini/legacy DQN text বা value direction/confidence-এ route নয়। Test করে engine age/input trust boundary স্পষ্ট ও fail-closed করুন; invalid/provider-error/blank explanation কোনো fallback prediction তৈরি করবে না। Legacy training চালুর আগে আলাদা অনুমোদন, deterministic offline repair ও evaluation আবশ্যক।

**ঠিক ফাইল:** `signal_assistant/engine.py`, `signal_assistant/bridge.py`, `signal_assistant/providers.py`, `signal_assistant/indicators.py`, `tests/test_signal_engine.py`, `tests/test_bridge.py`, `tests/test_journal_provider.py`; legacy path quarantine/repair আলাদা অনুমোদনে `train.py`, `env.py`।

**পরীক্ষা:** over-age/future timestamp, malformed/nonpositive/inconsistent candles, missing/stale feed; Gemini exception/missing/blank বা probability-সম্বলিত ব্যাখ্যা; প্রত্যেক ক্ষেত্রে no fallback. Training সংরক্ষণ করলে offline reset/step, chronological split, seed/data hash ও artifact safety test।

**পরিমাপযোগ্য যাচাই:** invalid, stale, missing বা provider failure input-এ output `WAIT`/error; confidence `null`; invented probability/accuracy নয়। Active bridge সব ক্ষেত্রেই candidate suppress করবে; কোনো model artifact/evaluation নেই—এ কথা সঠিকভাবে নথিভুক্ত থাকবে।

**ঝুঁকি/সীমা:** indicator unit test predictive validity নয়। Caller সরাসরি engine ব্যবহার করলে heuristic candidate সম্ভব; সেটিকে AI prediction, win rate বা trade instruction হিসেবে বর্ণনা করা যাবে না।

## Ticket T4 — ৩০ মিনিট horizon, reference ও settlement contract

**Priority:** P1—horizon/source যাচাই ছাড়া directional output বা countdown প্রকাশ নয়।

**সমস্যা ও প্রমাণ:** 30m feed granularity আছে, কিন্তু ৩০ মিনিটের prediction horizon নেই। Signal schema-তে reference price/source timestamp, expiry, settlement নেই। 30m freshness policy closed candle-কে ৬০ মিনিট পর্যন্ত fresh বলতে পারে। Coinbase-ExpertOption equivalence অজানা; Android chart identity পাঠায় না। Journal-এ free-text rule দিয়ে WAIT-ও CORRECT করা সম্ভব।

**কাজ:** কেবল ভবিষ্যৎ, আলাদাভাবে অনুমোদিত কাজ হিসেবে typed record contract প্রস্তাব: `horizon_seconds=1800`, issuance/reference source ও price timestamp, source/product, explicit expiry, unresolved/settled। Source match/freshness ব্যর্থ হলে WAIT/unknown। একই অনুমোদিত source-এ expiry observation, predeclared SIDEWAYS deadband ও missing/late price-এ UNRESOLVED নীতি না হওয়া পর্যন্ত কোনো direction/countdown enable নয়।

**ঠিক ফাইল:** `signal_assistant/engine.py`, `signal_assistant/market_feed.py`, `signal_assistant/bridge.py`, `signal_assistant/journal.py`; Android-এ `CaptureState.kt`, `MainActivity.kt`, `PythonBridgeClient.kt`; প্রস্তাবিত tests `tests/test_prediction_horizon.py`, `tests/test_bridge.py`, `tests/test_market_feed.py`, `tests/test_journal_provider.py`, `android/app/src/test/java/com/lucijk60/expertassistant/PredictionExpiryTest.kt`; সংশ্লিষ্ট `docs/architecture.md`, `docs/market-data-provider.md`।

**পরীক্ষা:** `expiry = policy-defined reference_at + 1800s`; exact expiry, stale/mismatched/missing quote, timezone, equality/deadband, delayed/gapped expiry observation; polling/refresh-এ absolute expiry অপরিবর্তিত; free-text-only outcome rejected/unresolved।

**পরিমাপযোগ্য যাচাই:** source/product, finite anchor, timezone-aware reference time ও freshness সব valid না হলে WAIT/unknown; source mismatch/late price accuracy-তে গণ্য নয়। Countdown থাকলে persisted absolute expiry থেকে হবে, polling-এ restart নয়।

**ঝুঁকি/সীমা:** 30m candle close issuance-time quote নয়; Coinbase spot ExpertOption/OTC payout/price নয়। যাচাইকৃত chart mapping ও same-source expiry data ছাড়া directional 30m prediction বৈধ করা যাবে না।

## Ticket T5 — Offline causal backtest contract (প্রথমে fixture-ভিত্তিক)

**Priority:** P1—legacy DQN/environment-কে performance evidence হিসেবে ব্যবহার রোধ।

**সমস্যা ও প্রমাণ:** Supported historical backtest API, pinned dataset/hash, causal evaluation, fees/spread/slippage/payout policy বা OOS report নেই। Legacy `env.py` Yahoo Finance history fetch করে, `current_step`/`current_steps` mismatch-এ reset ভাঙতে পারে, observation space-এর সঙ্গে returned dict মেলে না; `train.py`-তে seed/split/evaluation নেই। ৬৬ test pass backtest validity নয়।

**কাজ:** অনুমোদিত হলে আলাদা, fixture-only deterministic evaluator ও লিখিত methodology তৈরি; source/product/timeframe/hash, decision-time/fill-time, outcome/expiry, cost assumptions বাধ্যতামূলক। Missing/stale/misordered data-তে reject/WAIT। Legacy trainer-কে যাচাই ছাড়া supported route বলা বন্ধ; live execution-এর সঙ্গে সংযোগ নয়।

**ঠিক ফাইল:** নতুন `signal_assistant/backtest.py`, `tests/test_backtest.py`, `docs/backtesting.md`; সিদ্ধান্তসাপেক্ষে `env.py`, `train.py`; documentation-এ প্রয়োজন হলে `README.md`, `docs/architecture.md`।

**পরীক্ষা:** frozen fixture-এ repeat-run byte-identical output; prefix-invariance/future-price perturbation; strictly ordered unique timestamps; missing/gap/partial/stale rejection; signal time বনাম outcome time; explicit cost input না থাকলে net performance output নয়।

**পরিমাপযোগ্য যাচাই:** একই fixture/config-এ provenance hash ও ফল স্থিতিশীল; ভবিষ্যৎ candle যোগ/পরিবর্তনে অতীত signal বদলাবে না; invalid observation outcome count বাড়াবে না; source ExpertOption/OTC নামে relabel হবে না।

**ঝুঁকি/সীমা:** Yahoo MSFT, Coinbase spot ও ExpertOption quote পৃথক source/product। কোনো historical result, accuracy বা return বর্তমান বাস্তব পারফরম্যান্স প্রমাণ করে না।

## Ticket T6 — Prediction journal ও accuracy lifecycle

**Priority:** P1—যে কোনো accuracy প্রকাশের পূর্বশর্ত।

**সমস্যা ও প্রমাণ:** `verified_accuracy()` সব resolved row-তে WAIT-সহ CORRECT/(CORRECT+INCORRECT) করে; অডিটের test-এ WAIT/CORRECT থেকে 1.0 হয়েছে। `record_outcome()`-এর পরের call আগের INCORRECT overwrite করতে পারে। Expiry, outcome source/timestamp, append-only history, grouping/sample count নেই; runtime dashboard wiring-ও নেই.

**কাজ:** Prediction snapshot immutability, audited/append-only outcome event, reviewed evidence/source/rule/time, missing data-তে unresolved নির্ধারণ। Accuracy-তে eligible CALL/PUT-এর CORRECT ও INCORRECT অন্তর্ভুক্ত; WAIT/unresolved বাদ; empty denominator `None`/unknown এবং counts/provenance প্রকাশ। 30m/day/week/month UTC reporting bucket-কে candle timeframe থেকে পৃথক করুন। SQLite migration-এ পুরোনো row সংরক্ষণ।

**ঠিক ফাইল:** `signal_assistant/journal.py`; নতুন `signal_assistant/prediction_accuracy.py`, `tests/test_prediction_accuracy.py`; সম্প্রসারণ `tests/test_journal_provider.py`, `tests/test_journal_lifecycle.py`; `docs/architecture.md`, `docs/market-data-provider.md`।

**পরীক্ষা:** temporary SQLite; immutable record, INCORRECT overwrite rejection/audit, WAIT exclusion, INCORRECT denominator-এ থাকা, unresolved বাদ, zero-count unknown; direction/timeframe/grouping ও UTC period boundary; পুরোনো schema migration preservation।

**পরিমাপযোগ্য যাচাই:** fixture rows থেকে independent count/ratio মেলে; empty group-এ 0% নয় unknown; কোনো free-text-only বা source-unverified outcome eligible হয় না; migration-এ row হারায় না।

**ঝুঁকি/সীমা:** Coinbase data-কে verified ExpertOption outcome হিসেবে ব্যবহার করা যাবে না। ছোট sample/pooled direction বিভ্রান্তিকর; sample count ও provenance ছাড়া metric প্রকাশ নয়।

## Ticket T7 — Firebase/Auth/Firestore/FCM (আলাদা threat-model অনুমোদনসাপেক্ষ)

**Priority:** P1—cloud sync চালুর আগে UID/rules/secret boundary.

**সমস্যা ও প্রমাণ:** Android source/build/manifest-এ Firebase Auth, Firestore, FCM, Google sign-in বা account/settings/history UI নেই। Journal local SQLite। Firebase security rules/config নেই। `.gitignore`-এ Firebase config/service-account pattern নেই। Firebase incident বা Firebase data leak-এর প্রমাণও পাওয়া যায়নি।

**কাজ:** প্রথমে credential-free data-flow/threat-model doc। পরবর্তী পৃথক অনুমোদনে Auth repository, UID-scoped Firestore, strict schema/rules, privacy-limited data, opt-in FCM, logout/delete/token lifecycle. Firebase outage/auth failure-এ local-only/unknown; signal WAIT. Service-account private key, OAuth client secret, FCM send credential কোনো source/log/APK-তে নয়; mobile client config-কে privileged secret ভেবে ভুলও নয়—policy ও package/API restrictions নির্দিষ্ট করতে হবে।

**ঠিক ফাইল:** পরিকল্পিত `docs/firebase-integration.md`; অনুমোদনের পরে `android/build.gradle.kts`, `android/app/build.gradle.kts`, `android/app/src/main/AndroidManifest.xml`, `.gitignore`, `docs/security.md`, `docs/installation.md`, `.github/workflows/android-build.yml`; নতুন `auth/AuthRepository.kt`, `data/FirestoreSignalRepository.kt`, `data/UserSettingsRepository.kt`, `notifications/Eo2MessagingService.kt`, `ui/SettingsScreen.kt`, `ui/HistoryScreen.kt`; rules/test `firebase/firestore.rules`, `firebase.json`, `tests/firebase/firestore_rules.test.mjs` এবং সংশ্লিষ্ট Kotlin tests। `google-services.json` committed source নয়।

**পরীক্ষা:** Fake-backed Auth tests; signed-out অবস্থায় Firestore call 0; Emulator Rules-এ unauthenticated ও cross-UID deny, own-UID allowed; invalid schema deny; offline/permission error; token signout/delete; malformed push-এ no signal/order side effect; staged files/log/APK-তে privileged secret 0।

**পরিমাপযোগ্য যাচাই:** rules test-এ সব cross-user access denied, বৈধ own-user সীমিত CRUD pass; unauthenticated request count শূন্য; outage-এ false success নয়; push/order invocation শূন্য।

**ঝুঁকি/সীমা:** ভুল rules-এ cross-user disclosure; lockscreen notification privacy; account deletion/retention obligation। Firebase অনুপস্থিত—এটি সক্রিয় incident নয়। SDK/CI/device অনুপস্থিত থাকায় runtime evidence নেই।

## Ticket T8 — Dashboard state, freshness ও honest display

**Priority:** P2—বর্তমান WAIT boundary ঠিক রেখে status-age ambiguity মেটানো।

**সমস্যা ও প্রমাণ:** UI-তে `WAIT`, static not-calibrated confidence ও capture status আছে; price/chart/history/countdown নেই। PythonBridgeClient শুধু WAIT গ্রহণ করে। Bridge canonical WAIT/unknown; Android frame dimensions ছাড়া chart content পায় না। Capture callback থেমে গেলে status freshness expiry নেই—পুরোনো connected status থেকে যেতে পারে। Journal dashboard-এ যুক্ত নয়।

**কাজ:** Immutable typed dashboard state/reducer; timestamped status age; stale/error/missing-এ WAIT, unknown ও stale marker। Price card অনুমোদিত হলে source/time/product/timeframe label-সহ Coinbase spot—ExpertOption quote নয়। History হলে persisted row থেকে; fake accuracy/countdown/indicator নয়। Android metadata-only, no pixel/OCR সীমা বজায়।

**ঠিক ফাইল:** `MainActivity.kt`, `CaptureState.kt`, `PythonBridgeClient.kt`, `ProjectionService.kt`, প্রয়োজনে `signal_assistant/bridge.py`, `signal_assistant/market_feed.py`, `signal_assistant/journal.py`; নতুন Kotlin `DashboardStateTest.kt`, `PythonBridgeClientTest.kt`; সম্প্রসারণ Python bridge/feed/journal tests; `docs/architecture.md`, `docs/market-data-provider.md`।

**পরীক্ষা:** Fresh+complete fixture display fields; stale/gap/error/malformed/missing timestamp/data -> WAIT/null confidence/unknown; unexpected CALL/PUT reject; deterministic clock-এ age threshold cross করলে stale; callback timeout-এ connected status expire; UI states loading/stopped/unavailable/fresh/no-history।

**পরিমাপযোগ্য যাচাই:** invalid/stale/API error অবস্থায় পূর্বের value fresh দেখানো যাবে না; overlay ও main UI দুটোতেই WAIT; confidence null/not calibrated; কোনো fabricated metric/countdown নয়। Android tests/build ও device smoke আলাদাভাবে pass না হওয়া পর্যন্ত unverified বলুন।

**ঝুঁকি/সীমা:** Coinbase public spot-কে chart/broker quote বলা বিভ্রান্তিকর। Python journal Android UI-তে wired নয়। Compose/runtime যাচাই অডিটে হয়নি।

## Ticket T9 — Foreground notification visibility policy

**Priority:** P1—capture release-এর আগে দৃশ্যমান Stop notification নিশ্চিত করা।

**সমস্যা ও প্রমাণ:** Android API 33+ POST_NOTIFICATIONS request, foreground MediaProjection service ও `eo2_capture` low-importance ongoing Stop notification আছে; permission denial/service-start exception-এ fail closed। কিন্তু app-wide notifications বা channel disabled কি না check নেই। Signal alert/FCM নেই—বর্তমান capture notice trading alert নয়। Android device verification হয়নি।

**কাজ:** `eo2_capture` channel কার্যকর ও app notification enabled না হলে capture শুরু না করা; user-facing guidance ও stopped state। Signal WAIT/uncalibrated থাকাকালে কোনো signal alert নয়। FCM/dedupe/TTL implementation এই ticket-এ নয়।

**ঠিক ফাইল:** `ProjectionService.kt`, `MainActivity.kt`, `CaptureLifecycleTest.kt`, `tests/test_android_ci_contracts.py`, `docs/android-capture.md`; আলাদা অনুমোদিত alert feature হলে তবেই সংশ্লিষ্ট dedicated alert tests।

**পরীক্ষা:** API 32 বনাম 33+ permission policy; app-wide notification disabled, channel `IMPORTANCE_NONE`, permission grant/deny/revoke; failure-এ service/capture stopped; device-এ ongoing notification ও Stop behavior।

**পরিমাপযোগ্য যাচাই:** notification দৃশ্যমান না হওয়ার নির্ধারিত শর্তে capture session শুরু হয় না বা থামে; WAIT state অক্ষত; Python contract tests-এর ৪টি, JVM tests ও Android CI pass; API 32/33+ device matrix-এর ফল পৃথকভাবে নথিভুক্ত।

**ঝুঁকি/সীমা:** Python source test Android OS/OEM notification behavior প্রমাণ করে না। User/OEM setting notification suppress করতে পারে। কোনো signal alert বা FCM service বর্তমানে নেই।

## Ticket T10 — CI, release gating ও artifact প্রমাণ

**Priority:** P1—production release gate.

**সমস্যা ও প্রমাণ:** Python CI master push/PR-এ pytest/compile/sdist চালায়; Android CI debug tests/build/APK artifact চালানোর জন্য নির্ধারিত, কিন্তু নির্দিষ্ট current SHA-র pass প্রমাণ নয়। Gradle wrapper নেই। PyPI release workflow release publish-এ build/publish করে, test/install smoke gate নেই। Android production release signing/bundle/runtime verification নেই। Pages output manifest পরীক্ষা সীমিত। পুরোনো testing report stale.

**কাজ:** Tag-commit Python test, compile/build/install smoke-check pass হওয়ার আগে PyPI publish নয়; version/tag consistency. Android release-কে device/emulator/runtime evidence ও approved production artifact path না হওয়া পর্যন্ত hold। Bridge stale/error ও Android client failure case যোগ; CI run SHA/result এবং docs fresh করা। কোনো signing secret/artifact publish explicit অনুমোদন ছাড়া নয়।

**ঠিক ফাইল:** `.github/workflows/python-publish.yml`, `.github/workflows/python-app.yml`, `.github/workflows/android-build.yml`, `.github/workflows/static.yml`, `android/app/build.gradle.kts`, প্রয়োজনে `android/gradlew`, `android/gradle/wrapper/gradle-wrapper.properties`; `tests/test_bridge.py`, নতুন `PythonBridgeClientTest.kt`, প্রয়োজনে Android instrumentation tests; `tests/test_pages_routes.py`, `docs/testing-report.md`, `docs/android-capture.md`, নতুন `docs/release-checklist.md`।

**পরীক্ষা:** fake-feed bridge 503/WAIT, stale/incomplete canonical WAIT; Android client network/non-2xx/malformed/unexpected-direction WAIT; Python 3.10/3.12 exact tag; Android JVM/debug build ও অনুমোদিত emulator API 33/35; Pages artifact allowlist; no secret/pixel/order checks।

**পরিমাপযোগ্য যাচাই:** exact release SHA-তে green prerequisite ছাড়া publish step চলে না; Python versions, Android build/runtime ও device checklist আলাদা; approved artifact-এ privileged secret 0; failure cases 100% WAIT/null confidence/unknown; Pages output allowlist pass। CI config-কে workflow result হিসেবে দাবি করা যাবে না।

**ঝুঁকি/সীমা:** Debug APK production build নয়। বর্তমান environment-এ Gradle/SDK/ADB নেই; বর্তমান Android runtime status unverified। Historical token-shaped candidates live secret প্রমাণ নয়, তবে পৃথকভাবে যাচাই/revoke করতে হবে যদি সত্য হয়।

## নির্ভরতার ক্রম

1. **T1** — exact-commit baseline ও পরিষ্কার verification নথি; সব implementation-এর আগে।
2. **T2 + T3** — data parsing/trust boundary এবং signal/provider no-fabrication tests; আলাদা শাখায় চলতে পারে, উভয়ই fail-closed ভিত্তি।
3. **T4 + T5** — horizon/settlement contract এবং offline causal-evaluation contract; T2/T3-এর valid input contract-এর ওপর নির্ভরশীল। কোনো direction enable নয়।
4. **T6** — immutable evidence ও outcome rules; T4-এর expiry/source semantics এবং T5-এর evaluation discipline-সহ review দরকার; T6 pass হওয়ার আগে accuracy UI নয়।
5. **T8** — safe state/price/history UI; T2/T3 freshness semantics, T6 verified outcome contract, T4 expiry (countdown থাকলে) settle হওয়ার পর।
6. **T9** — capture foreground notification visibility check স্বতন্ত্র safety task; alert extension হলে T3/T4 validation ছাড়া নয়।
7. **T7** — Firebase threat/data-flow review প্রথমে; cloud wiring শুধু privacy/schema/UID rules/account deletion ও secret policy অনুমোদনের পরে। History sync থাকলে T6 contract-এর ওপর নির্ভরশীল।
8. **T10** — release gate ও production release সর্বশেষ; সকল প্রযোজ্য ticket test/runtime verification, exact SHA evidence ও maintainer approval-এর পরে।

## নিরাপদ staged implementation পরিকল্পনা

**Stage 0 — baseline (T1):** source অপরিবর্তিত রেখে clean exact HEAD-এ offline pytest, compileall, sdist চালান; ফল বর্তমান SHA-সহ testing report-এ লিখুন। Android/CI অনুপস্থিত হলে স্পষ্টভাবে unverified। এটি প্রথম testable কাজ; কোনো market/API call নয়।

**Stage 1 — deterministic safety tests (T2/T3):** in-memory fake responses দিয়ে Boolean/fractional/misaligned feed test এবং stale/error/provider test যোগ; বর্তমান canonical WAIT/null-confidence আচরণ regression হিসেবে pin করুন। কেবল failing tests ও locally reproducible parsing fix-এর মতো সত্যিই যাচাইযোগ্য সীমিত code change; live feed/broker call নয়।

**Stage 2 — লিখিত contract, কোনো prediction enable নয় (T4/T5/T6):** horizon, reference/settlement, offline causal backtest এবং journal eligibility/bucket semantics-এর fixture-driven contract/tests আগে। Test-এ অনির্ধারিত data -> WAIT/UNRESOLVED; কোনো confidence, accuracy বা profitability claim নয়। SQLite migration বা accuracy API কেবল reviewed contract ও preservation tests-এর পরে।

**Stage 3 — Android capture safety (T9), তারপর display (T8):** notification visibility policy-র pure/JVM test দিয়ে শুরু; CI/device-এ যাচাই। Dashboard state reducer ও clock-driven stale tests pass হলে metadata/source-labelled UI; কোনো chart recognition, fake price, countdown বা accuracy নয়।

**Stage 4 — Firebase (T7), explicit approval only:** credential-free threat model, Emulator Rules tests, fake repository tests; UID-scoped implementation. Privileged secret source/APK-তে নয়; missing config/offline অবস্থায় local-only ও WAIT। Firebase integration বর্তমান baseline কাজের পূর্বশর্ত নয়।

**Stage 5 — release gate (T10):** exact-tag Python/Android tests, clean install, approved emulator/device matrix, artifact/secret scan ও CI run evidence। সব release blocker বন্ধ না হওয়া পর্যন্ত production publish নয়। কোনো stage-এই broker/order API, live trade, fabricated probability/confidence/accuracy বা Firebase secret প্রকাশ নয়।

**বর্তমান কাজের ফল:** কেবল এই রিপোর্ট তৈরির জন্য নির্ধারিত ফাইল লেখা হয়েছে; source code, tests, workflow, Firebase config বা build artifact পরিবর্তন করা হয়নি।
