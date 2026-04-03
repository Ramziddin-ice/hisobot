# 🏢 Kommunal Xizmatlar Boshqaruv Tizimi

Bino kommunal xarajatlarini (elektr, gaz, suv) boshqarish va hisobot tayyorlash uchun Django loyiha.

## 📋 Imkoniyatlar

- **Admin panel** orqali barcha ma'lumotlarni kiritish
- Ijarodorlar (Office, ZIYOOKLINE, MVP, ATRIUM) boshqaruvi
- Hisoblagichlar ro'yxati va ko'rsatkichlarni kiritish
- Narxlar (tariflar) boshqaruvi
- Isitish mavsumi foizlari
- **Excel hisobot** yuklab olish (barcha resurslar bo'yicha)
- **Dashboard** — umumiy statistika ko'rish

## 🚀 O'rnatish

```bash
# 1. Virtual muhit yaratish
python -m venv venv
source venv/bin/activate  # Linux/Mac
# yoki: venv\Scripts\activate  # Windows

# 2. Kutubxonalarni o'rnatish
pip install -r requirements.txt

# 3. Migratsiya
python manage.py makemigrations kommunal
python manage.py migrate

# 4. Superuser yaratish
python manage.py createsuperuser

# 5. Serverni ishga tushirish
python manage.py runserver
```

## 📖 Foydalanish

### Ma'lumot kiritish tartibi:

1. **Admin panel** (`/admin/`) ga kiring
2. **Ijarodorlar** qo'shing: Office, ZIYOOKLINE, MVP, ATRIUM
3. **Hisoblagichlar** qo'shing (har bir ijarador uchun suv, gaz, elektr)
4. **Narxlar** kiriting (har oy uchun resurs narxlari)
5. **Oylik ko'rsatkichlar** kiriting (oldingi va joriy qiymatlar)

### Hisobot olish:

- **Dashboard** (`/`) — oylik statistikani ko'rish
- **Excel yuklab olish** — tugmani bosing yoki `/export/` sahifasiga o'ting
- Filtrlash: `/export/?yil_from=2024&yil_to=2025`

### Mavjud Excel fayllardan import:

```bash
python manage.py load_excel_data /path/to/excel/files/
```

## 📊 Excel hisobot tarkibi

1. **Umumiy xarajatlar** — barcha resurslar bo'yicha yig'ma
2. **Elektr energiya** — kVt sarfi, narx, ijarodorlar bo'yicha
3. **Gaz** — m³ sarfi, narx, ijarodorlar bo'yicha
4. **Sovuq suv** — m³ sarfi, ijarodorlar bo'yicha
5. **Issiq suv** — m³ sarfi, ijarodorlar bo'yicha
6. **Ijarodorlar bo'yicha** — har bir ijarador uchun umumiy xarajat

## 🗂 Loyiha tuzilmasi

```
kommunal_project/
├── config/             # Django sozlamalari
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── kommunal/           # Asosiy ilova
│   ├── models.py       # Ma'lumotlar modellari
│   ├── admin.py        # Admin panel sozlamalari
│   ├── views.py        # Dashboard va export
│   ├── export.py       # Excel hisobot generatori
│   ├── urls.py
│   └── management/     # Boshqaruv buyruqlari
│       └── commands/
│           └── load_excel_data.py
├── templates/
│   └── kommunal/
│       └── dashboard.html
├── manage.py
├── requirements.txt
└── README.md
```
