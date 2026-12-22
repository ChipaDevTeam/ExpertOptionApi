# EO2: স্থির প্রযুক্তিগত অডিট রিপোর্ট

## প্রস্তুতি-রায়

**রায়: Android signal-only সহকারী হিসেবে এই রিপোজিটরি বর্তমান অবস্থায় প্রস্তুত নয়।** নিরীক্ষিত Python কোডে সরাসরি অর্ডার পাঠানোর পদ্ধতি এবং স্বয়ংক্রিয় `Buy()`-পথ আছে; একই সঙ্গে WebSocket TLS যাচাই নিষ্ক্রিয় করা হয়েছে, এবং সোর্সে token-সদৃশ গোপন মান রয়েছে। নিরীক্ষিত কোনো ফাইলে Android `MediaProjection`-এর ব্যবহারকারী-অনুমোদন প্রবাহ বা মানুষের স্পষ্ট সিদ্ধান্ত ছাড়া ট্রেড ঠেকানোর কার্যকর সীমা দেখা যায়নি। এটি Stage 1-এর স্থির পর্যালোচনা: কোনো কোড চালানো, পরীক্ষা বা build করা, ফাইল সম্পাদনা, নেটওয়ার্ক/API কল কিংবা ট্রেড করা হয়নি।

**নিরীক্ষার লক্ষ্য:** ব্যবহারকারী-অনুমোদিত Android screen capture থেকে পর্যবেক্ষণ করে কেবল সংকেত দেখানো; ট্রেডের সিদ্ধান্ত ও প্রতিটি ট্রেডের কার্যক্রম মানুষের হাতে রাখা; credentials সুরক্ষিত রাখা; অননুমোদিত বা private endpoint ব্যবহার না করা।

## গুরুতরতার ক্রমে প্রধান ফলাফল

### উচ্চ: অর্ডার পাঠানো ও স্বয়ংক্রিয় ট্রেডের পথ

`ExpertOptionAPI/expert.py:108-158`-এ `Buy()` caller-নির্ধারিত amount, type, asset এবং `isdemo` নিয়ে `buyOption` পাঠায়। `expert.py:124-131`-এ expiration error-এর পর retry-ও আছে; সেখানে `attempts = 10`-এর পর `for attempt in attempts` করা হয়েছে, যা integer-কে iterate করতে গিয়ে `TypeError` ঘটায়। এই API-তে প্রতি অর্ডারে মানুষের নিশ্চিতকরণের কোনো gate নিরীক্ষিত অংশে নেই, এবং demo-only enforcement-ও নেই।

দুটি Alligator implementation সংকেতের শর্তে সরাসরি `bot.Buy()` ডাকে: `ExpertOptionAPI/indicators.py:134-148` এবং `ExpertOptionAPI/api/prebuild/bot/aligator.py:59-71`। `indicators.py:52-76`-এ retry-ও রয়েছে। `aligator.py:59-61`-এ module-level API initialization ও connect আছে, আর `aligator.py:47-57,59-71`-এ polling/evaluation loop। ফলে এটি শুধু signal প্রকাশের নকশা নয়; সংশ্লিষ্ট পথ import বা চালু হলে অর্ডার-চেষ্টা হতে পারে। `test1.py:191-210,219-220,251-261`-এ buy/sell দুই শাখাতেই `bot.Buy()` এবং পুনরাবৃত্ত loop পাওয়া গেছে। সেখানে `isdemo=1` ব্যবহার করা হলেও মানুষের অনুমোদন যুক্ত হয় না; live-account কার্যকারিতা বা API-র বাহ্যিক সামঞ্জস্য এই অডিটে যাচাই করা হয়নি।

`ExpertOptionAPI/api/backend/ws/channels/base.py:18-30`-এর authenticated transport caller-প্রদত্ত action/message token-সহ পাঠায়, কিন্তু read-only allowlist বা human-confirmation check নেই। `ExpertOptionAPI/api/constants.py:127-129`-এর `BuyData` `buyOption` payload বানায়; ওই helper নিজে অর্ডার পাঠায়—এমন প্রমাণ নেই। Root `env.py`-তে discrete buy/sell simulation আছে, কিন্তু নিরীক্ষিত ওই ফাইলে বাহ্যিক অর্ডার-সাবমিশনের প্রমাণ নেই। এই পার্থক্যগুলো বজায় রেখে বলা যায়, সরাসরি execution-ঝুঁকি মূল ExpertOption API ও Alligator/test script-এ প্রতিষ্ঠিত; প্রতিটি সহায়ক module-এর আচরণ এক নয়।

Tracked `__pycache__/indicators.cpython-311.pyc`-এর static disassembly-তে `amount=100`, call/put, `isdemo`সহ bot-call ও retry-র ঐতিহাসিক/কম্পাইলড পথ দেখা গেছে। এটি artifact-এর প্রমাণ; এটি বর্তমান source বা deployed runtime-এ লোড হয়—এমন প্রমাণ নয়। Dockerfile-এর `COPY . .`-এর কারণে tracked artifact container build context-এ কপি হতে পারে।

**প্রয়োজনীয় ব্যবস্থা:** observation ও signal স্তর থেকে সব order-submission/retry পথ সরিয়ে দিন। Authenticated transport-এ ডিফল্টভাবে read-only allowlist প্রয়োগ করুন এবং execution action প্রত্যাখ্যান করুন। পণ্যের প্রতিটি signal যেন কেবল timestamp-সহ উপস্থাপিত হয়; আলাদা, স্পষ্ট মানব-ক্রিয়া ছাড়া কোনো order path থাকবে না। এই audit-এ কোড পরিবর্তন করা হয়নি।

### উচ্চ: পরিবহন নিরাপত্তা ও গোপনীয়তা

দুটি WebSocket path-এই TLS certificate যাচাই বন্ধ। `ExpertOptionAPI/expert.py:215-225` এবং `ExpertOptionAPI/api/backend/client.py:55-65`-এ `check_hostname=False` ও `cert_reqs=ssl.CERT_NONE` আছে। এতে endpoint পরিচয় যাচাই হয় না; অনিরাপদ নেটওয়ার্কে session token ও বার্তা interception বা impersonation-এর ঝুঁকিতে পড়ে।

`ExpertOptionAPI/expert.py:45` initialization-এ raw token log করে। `ExpertOptionAPI/api/backend/client.py:21-28,73-80`-এ client-প্রতি `expert.log` FileHandler যোগ হয় এবং পূর্ণ inbound message INFO-তে log হয়। ফলে token বা account/profile-জাতীয় payload log-এ থেকে যেতে পারে; বারবার client তৈরি হলে duplicate handler-ও হতে পারে।

`ExpertOptionAPI/api/prebuild/bot/aligator.py:59-61` এবং `ExpertOptionAPI/api/prebuild/bot/rsi.py:10-12,37-40`-এ একই token-সদৃশ literal আছে; `test1.py:12-13,16,21,219` ও `test2.py:134`-এ আরও token-সদৃশ মান আছে। এগুলো বৈধ বা এখনো সক্রিয়—এটি যাচাই করা হয়নি। বৈধ হয়ে থাকলে repository history-সহ exposure-এর পরিসর ধরে credential revoke/rotate করা উচিত।

**প্রয়োজনীয় ব্যবস্থা:** TLS-এর CA ও hostname যাচাই পুনরায় চালু করে invalid certificate-এ fail closed করুন। Token বা পূর্ণ payload log করা বন্ধ করে সংবেদনশীল ক্ষেত্র redact করুন, log retention/permission সীমিত করুন। Source/history-তে genuine secret থাকলে rotate করে secret store বা সুরক্ষিত runtime configuration থেকে নিন।

### উচ্চ: Android ও ব্যবহারকারী-অনুমতির মূল ঘাটতি

নিরীক্ষিত file set-এ Android application, `MediaProjection` permission/consent flow, screen/chart capture বা Android-এ signal দেখানোর implementation নেই। মানুষের প্রতিটি trade সিদ্ধান্ত ও কার্যক্রমে অংশ নেওয়ার enforceable UI/architecture-ও নেই। এটি নিরীক্ষিত scope-এর ঘাটতি; পুরো repository-তে অন্যত্র এমন implementation আছে কি না, তা এই ফলাফল দিয়ে স্থির হয় না।

**প্রয়োজনীয় ব্যবস্থা:** পরবর্তী implementation ধাপে Android app-এর explicit user-granted `MediaProjection` অনুমতি, অনুমতি প্রত্যাহার/সেশন শেষের আচরণ, কেবল অনুমোদিত screen content-এর পর্যবেক্ষণ, এবং signal-only ফল প্রদর্শনের নকশা ও পরীক্ষা নির্ধারণ করুন। UI বা background service থেকে order API-তে কোনো call path থাকবে না—এটি architecture ও automated test-এ যাচাই করুন।

## অন্যান্য গুরুত্বপূর্ণ correctness ও reliability ঝুঁকি

| গুরুতরতা | প্রমাণ ও অবস্থান | প্রভাব |
|---|---|---|
| উচ্চ | `ExpertOptionAPI/api/backend/client.py:73-81`-এ `on_message` সব input-এ `.decode('utf-8')` ডাকে। | WebSocket text callback যদি `str` দেয়, `AttributeError` হতে পারে এবং message parse/dispatch থেমে যায়। bytes ও str আলাদা করে সামলাতে হবে। |
| উচ্চ | `ExpertOptionAPI/api/backend/client.py:30-36,38-69,141-160`-এ initial `run_forever()` start path নেই; reconnect কেবল error/close callback থেকে। | বাহ্যিকভাবে `reconnect()` না ডাকলে প্রথম connection স্থাপিত হয় না। |
| উচ্চ | `ExpertOptionAPI/api/backend/ws/profile.py:4-21`-এ `self.api` initialize করা হয় না; `get()` তা ব্যবহার করে। | `get()` প্রথমে `AttributeError` দেয়; client constructor-ও api ও token চায়, কিন্তু call-এ শুধু api আছে। Profile request পাঠানো/response সংগ্রহের পথও নেই। |
| উচ্চ | Root `env.py:12-15,29-37,51-55,89-95`-এ `current_steps` ব্যবহারের বিপরীতে `_get_obs()` `current_step` পড়ে/বদলায়। | `reset()`-এ প্রথম observation ফেরানোর আগেই `AttributeError` হতে পারে। |
| উচ্চ | `env.py:16-24,46-50`-এ `(10,)` `Box` ঘোষিত, কিন্তু `_get_obs()` তিনটি array-সহ dict ফেরায়; `price_history`-এর দৈর্ঘ্য পরিবর্তনশীল। | ঘোষিত observation space ও ফেরত দেওয়া observation মিলছে না; agent/wrapper validation-এ ব্যর্থতা হতে পারে। |
| উচ্চ | Root `indicators.py:6-27`-এ RSI averages `None` দিয়ে শুরু, `calculate()` সেগুলো গণনা না করেই arithmetic করে। | নতুন RSI instance-এ calculation ব্যর্থ হয়। |
| মাঝারি | `ExpertOptionAPI/expert.py:55-57,210-255,395-428`-এ নির্মাণের সময় daemon ping thread, timeout-বিহীন tight connection poll এবং অনন্ত reconnect loop। | lifecycle অনির্দেশ্য, connection ব্যর্থ হলে CPU spin বা অনির্দিষ্ট block, shutdown নিয়ন্ত্রণ অনুপস্থিত। |
| মাঝারি | `expert.py:431-459`-এ fixed 5-second sleep; default `ns=None`-এ request ID তৈরি হয় না। | response দেরি হলে ভুল ফল; concurrent call-এ shared global data থেকে stale/mismatched response হতে পারে। |
| মাঝারি | `indicators.py:80-82,95-117,150-168`-এ RSI wrapper-এর helper list of dict ফেরায়, কিন্তু constructor nested `data['message']['candles']` আশা করে। | নিজস্ব helper output দিয়ে wrapper চালালে schema mismatch-এ `TypeError`। `rsi.py:9-15,37-40`-এ `__ini__` typo ও import-time কাজও আছে। |
| মাঝারি | `test2.py:28-36,102-108`-এ NumPy array-তে `.iloc` ব্যবহার। | `decide_action()` এ `AttributeError` ঘটায়। `test1.py:56-79`-এ RSI zero/flat-loss edge case সামলায় না এবং configured period-এর বদলে hard-coded 14 ব্যবহার করে। |
| মাঝারি | `ExpertOptionAPI/api/global_values.py:1-20`-এ process-global mutable session/data slot। | concurrent session বা callback-এ stale/cross-session data ঝুঁকি; per-client ownership ও synchronization নেই। |
| মাঝারি | `ExpertOptionAPI/api/backend/client.py:141-146` error callback signature ভুলভাবে ধরা হয়েছে। | callback convention অনুযায়ী প্রকৃত exception log নাও হতে পারে। |
| মাঝারি | `env.py:169-172` registration entry point `expert_option_trading:ExpertOptionTradingEnv`, কিন্তু নিরীক্ষিত class `env.py`-তে। | আলাদা matching module না থাকলে `gym.make()` import ব্যর্থ হতে পারে। |
| মাঝারি | `env.py:51-55,57-64,102-103` reset observation-only এবং step চার-item tuple ফেরায়; version contract নেই। | Gym/Gymnasium সংস্করণভেদে API contract mismatch হতে পারে। |
| নিম্ন | `ExpertOptionAPI/expert.py:73-106,163-208` candle history-তে asset ID `240` hard-coded। | অন্য asset-এর history চাওয়ার input নেই; নির্বাচিত instrument-এর বদলে ভুল instrument বিশ্লেষণের ঝুঁকি। |
| নিম্ন | `env.py:123-148`, `ExpertOptionAPI/indicators.py:31-35`, `test1.py:160-189`-এ Alligator নামে SMA convolution ও prepend করা NaN shift আছে। | নথিভুক্ত SMMA/সময়-সারিবদ্ধ forward displacement-এর সমতুল্য নয়; একই candle-এ তুলনা হচ্ছে কি না নিশ্চিত নয়। |

## ডকুমেন্টেশনের দাবি বনাম পর্যবেক্ষিত কোড

`README.md:9,26-29,84,92-108` automated trading ও strategy-র কথা বলে এবং `Buy()`-সহ পুনরাবৃত্ত order উদাহরণ দেয়। `index.html:11-12,34-40` ও `docs/index.html:11-12,34-40` programmatic automated trading ও `api.buy(...)` উদাহরণ দেখায়। এগুলো documentation-এর দাবি/নির্দেশনা; Android `MediaProjection` বা signal-only implementation-এর প্রমাণ নয়।

`docs/real_docs/get_started.md` কেবল heading-এ সীমিত। `docs/test.md`, `docs/test_mac.md`-এ placeholder text এবং `docs/test.html`-এ শুধু `<h1>test</h1>` আছে। HTML overview TOC-তে `#overview` link-আছে, কিন্তু সংশ্লিষ্ট heading-এ matching `id` নেই। Root ও docs entry page একই 53-line content হওয়ায় পরবর্তীতে অসামঞ্জস্যের ঝুঁকি আছে। README ও HTML-এ username/password literal argument হিসেবে দেখানো হয়েছে; যদিও মানগুলো placeholder, উদাহরণটি inline credential ব্যবহারে উৎসাহ দিতে পারে।

ডকুমেন্টেশনকে বাস্তব implementation-এর সঙ্গে মিলিয়ে নিতে হবে। README বা HTML-এ নতুন MediaProjection/consent বা safety বৈশিষ্ট্য লেখা যাবে না, যতক্ষণ না তা তৈরি ও যাচাই করা হয়েছে।

## API চুক্তি, protocol ও অনুমোদন

`ExpertOptionAPI/api/constants.py:10-16,38-121,127-129`-এ websocket host, action name, protocol version 18, message fields ও `buyOption` payload hard-code করা। নিরীক্ষিত অংশে protocol negotiation, schema validation বা contract test নেই। `constants.py:13`-এ `HONG_CONG` বানানটি line 6-এর `HONG_KONG`-এর সঙ্গে মেলে না। `constants.py:96-99`-এ timezone `360` স্থির।

এই অডিট external ExpertOption approval, API compatibility বা protocol-এর বৈধতা যাচাই করেনি। কোনো private/অননুমোদিত endpoint ব্যবহৃত হয়েছে—এমন সিদ্ধান্তও কেবল এই ফলাফল থেকে করা যায় না। endpoint ও protocol-এর অনুমোদিত উৎস এবং ব্যবহার-সীমা আলাদা করে নথিভুক্ত ও যাচাই করতে হবে; এমন যাচাই না হওয়া পর্যন্ত private endpoint নির্ভরতা গ্রহণ করা উচিত নয়।

## Dependencies, packaging, CI ও license

`setup.py:13-20`-এ `pause` ও `websocket_client` আছে, কিন্তু `requirements.txt:1-3`-এ নেই। উভয় তালিকায় `websocket`-ও আছে; প্রকল্পে কোন WebSocket distribution/API উদ্দেশ্য, তা স্পষ্ট নয়। dependency version pin করা নেই, Python support range-ও ঘোষিত নয়। `setup.py:3-4` README-কে current working directory-র relative path দিয়ে খোলে, ফলে অন্য directory থেকে build ব্যর্থ হতে পারে। `setup.py` license metadata দেয় না, যদিও repository-তে `LICENSE:1-21`-এ MIT text আছে।

`Dockerfile:2` Python 3.8-slim ব্যবহার করে, যা end-of-life; `.github/workflows/python-app.yml:22-25` Python 3.10 পরীক্ষা করে। tracked `.pyc` CPython 3.11 artifact-ও আছে। এ runtime-গুলো পরস্পর সামঞ্জস্যপূর্ণভাবে ঘোষিত বা যাচাইকৃত নয়। `Dockerfile:11-14` unpinned dependency install করে এবং legacy `python setup.py install` চালায়।

`.github/workflows/static.yml:36-43` checkout root (`.`) artifact হিসেবে Pages-এ পাঠায়; curated site-output directory নেই। `.github/workflows/python-publish.yml:11-14,29-39` release event-এ publish করে, কিন্তু ওই workflow-তে publish-এর আগে release tag-এর tests/lint/install smoke check নেই। GitHub Actions-এ পুরোনো major version tag-ও আছে: `python-app.yml:21-25`, `python-publish.yml:24-28`, `static.yml:32-43`। `.gitignore:1-6` `__pycache__/` বা `*.py[cod]` বাদ দেয় না; অডিটে 20টি tracked CPython 3.11 `.pyc` artifact তালিকাভুক্ত হয়েছে।

`.pyc` ফাইলের অধিকাংশ component review-এ binary হিসেবে শুধু উপস্থিতি নথিবদ্ধ হয়েছে, খোলা বা চালানো হয়নি। Build/hygiene unit-এ কয়েকটি `.pyc` static disassembly করা হয়েছে; সেগুলোও execute করা হয়নি।

## পরীক্ষা, অডিট কভারেজ ও সীমা

এই report দশটি unit audit-এর সরবরাহকৃত ফল একত্র করে। Scope-এ ছিল API core, WebSocket transport, constants/globals/exceptions, indicator/bot code, root analysis/environment, training ও test scripts, packaging/license, README/Markdown, HTML pages, GitHub workflows/container/repository hygiene। সব unit-এ লক্ষ্য revision ছিল `24f539cc75e067921dde38ac2333d29ce04213ed`; repository-র requested shallow public-master checkout-এ এই commit-ই audit target হিসেবে উল্লেখিত।

Audit unit failure: **কোনো unit failure জানানো হয়নি (`[]`)।** এ তথ্য test/build success বোঝায় না। কোনো test, dependency install, build, lint, runtime check বা external API পরীক্ষা চালানো হয়নি। Repository code execute করা হয়নি, কোনো ফাইল বদলানো হয়নি, এবং project network/API call বা trade করা হয়নি।

Scope-এর বাইরে থাকা repository ফাইলগুলো এই সমন্বিত ফলের মাধ্যমে পর্যালোচিত বলে দাবি করা হচ্ছে না। অধিকাংশ bytecode artifact খোলা বা decode করা হয়নি; নির্দিষ্ট build/hygiene unit-এ উল্লিখিত artifact-গুলো statically disassemble করা হয়েছিল। নিরীক্ষিত unit-গুলোতে Android app বা MediaProjection implementation নেই, তবে unreviewed repository areas সম্পর্কে এ থেকে সিদ্ধান্ত নেওয়া যায় না। কোনো বাহ্যিক protocol evidence বা test suite ফল সরবরাহ করা হয়নি।

## প্রস্তাবিত পরবর্তী পদক্ষেপ

1. **নিরাপত্তা আটকে দিন:** real হলে embedded token revoke/rotate করুন; সোর্স ও history থেকে secret সরানোর পরিকল্পনা করুন। TLS certificate/hostname verification ফিরিয়ে আনুন এবং token/payload logging বন্ধ করুন।
2. **Execution boundary স্থাপন করুন:** signal/indicator/API observation layer-এ `Buy()` এবং order-retry call সরান; transport-এ read-only action allowlist বসান। static test দিয়ে নিশ্চিত করুন signal path থেকে order API-তে পৌঁছানো যায় না।
3. **Android scope নির্দিষ্ট করুন:** `MediaProjection`-এর স্পষ্ট user consent, session lifecycle, সীমিত screen observation, signal presentation এবং কোনো trade execution না থাকার acceptance criteria লিখুন। Android implementation ও permission revocation আচরণ আলাদা করে যাচাই করুন।
4. **Reliability ঠিক করুন:** WebSocket message parsing, initial connect/close, response correlation ও timeout; profile client contract; shared state; indicator data schema; Gym spaces ও API version; import-time side effect—এসবের জন্য deterministic unit test যোগ করুন।
5. **Build ও release ঠিক করুন:** supported Python version বেছে CI/container এক করুন; dependencies-এর একক canonical তালিকা ও constraints রাখুন; `.pyc`-গুলো version control/build input থেকে বাদ দিন; curated Pages output deploy করুন; release প্রকাশের আগে tag-targeted checks gate করুন।
6. **Documentation/API compatibility:** documentation-কে verified implementation-এ সীমিত করুন। endpoint/protocol contract-এর অনুমোদিত উৎস যাচাই করে versioned schema ও fixture test যোগ করুন; ততক্ষণ API compatibility বা external approval দাবি করবেন না।
