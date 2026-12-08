# SozSheber Telegram boti

Bot shaxsiy Telegram chatidagi qoraqalpoqcha lotin yozuvidagi matnni tekshiradi. Neyron tarmoq va lug‘atda topilmagan so‘zlarni ajratib, har biriga uchta tavsiyagacha beradi. Bir xil yozilgan so‘z takrorlansa, javobda bir marta ko‘rsatiladi.

## Windows’da Start_Bot_Windows.cmd orqali ishga tushirish

1. ZIP faylni to‘liq oching va loyiha papkasidagi `Start_Bot_Windows.cmd` faylini ikki marta bosing.
2. Terminal so‘raganda BotFather tokenini joylang va Enter bosing. Token yozilayotganda ekranda ko‘rinmaydi.
3. Terminalda bot username’i ko‘ringach, Telegram’da botga `/start` yuboring. Bot javob berib turishi uchun terminalni ochiq qoldiring.

## Windows’da PowerShell orqali ishga tushirish

1. ZIP faylni oching. Ichidagi `SozSheber_Telegram_Bot` papkasiga kiring va shu papkada Terminal yoki PowerShell oching. Python 3.11 yoki 3.12 ishlating.
2. Quyidagi buyruqlarni ketma-ket bajaring.

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe bot.py --check "Men jaqsi kitap oqiwdi jaqsı kóremen."
   
3. Telegram’da [@BotFather](https://t.me/BotFather) botini oching. `/newbot` yuboring, bot nomi va oxiri `bot` bilan tugaydigan username tanlang. BotFather bergan tokenni nusxalang va maxfiy saqlang.
4. Quyidagi buyruqni kiriting. Terminal `BotFather tokeni` deb so‘raganda tokenni joylang va Enter bosing. Token kiritilayotganda ekranda ko‘rinmaydi.

   ```powershell
   .\.venv\Scripts\python.exe bot.py
   ```

5. Telegram’da yangi botingizni oching, `/start` bosing va mahalliy testdagi jumlani yuboring. Bot ishlashi uchun terminalni ochiq qoldiring. To‘xtatish uchun Ctrl+C bosing.

Linux yoki macOS’da virtual muhitni `python3 -m venv .venv` bilan yarating. Buyruqlardagi `py` o‘rniga `python3`, virtual muhit Python yo‘li o‘rniga `./.venv/bin/python` ishlating.

## Model qanday ishlaydi

`sozsheber_model.pkl` loyiha ichida joylashgan. Undagi lug‘at, TF-IDF vektorlashtirgichi va oldindan hisoblangan vektorlardan foydalaniladi. Bot variantlarni o‘xshashlik, qoraqalpoqcha harflarning yozilishi va tahrir masofasi orqali saralaydi. Matn avtomatik almashtirilmaydi.

Model aniqligi lug‘atga bog‘liq. Masalan, lug‘atda ham `sálem`, ham `salem` borligi uchun ikkisi ham hozir tekshiruvdan o‘tadi. Lug‘atga kirmagan ism yoki to‘g‘ri so‘z ham shubhali chiqishi mumkin. Tavsiyalarni jumla ma’nosiga qarab tanlang.

Bot serverda ham qo‘lda token kiritmasdan ishga tushishi uchun `TELEGRAM_BOT_TOKEN` muhit o‘zgaruvchisini sozlash mumkin. Shu token bilan botning bir nusxasini ishga tushiring. Loyiha tarkibidagi o‘z modelingizni ishlating, chunki Python pickle fayllari yuklanganda kod bajarishi mumkin.
