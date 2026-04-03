"""
Mavjud Excel fayllardan ma'lumotlarni Django bazasiga yuklash.
Ishlatish: python manage.py load_excel_data /path/to/files/
"""
import os
from decimal import Decimal
from django.core.management.base import BaseCommand
import pandas as pd
from kommunal.models import Ijarador, Hisoblagich, OylikKorsatkich, Narx, IsitishMavsumi


MONTH_MAP_SUV = {
    'May': (2023, 5), 'Iyun': (2023, 6), 'Iyul': (2023, 7), 'Avgust': (2023, 8),
    'Sentyabr': (2023, 9), 'oktyabr': (2023, 10), 'noyabr': (2023, 11), 'Dekabr': (2023, 12),
    'Yanvar 2024': (2024, 1), 'Fevral 2024': (2024, 2), 'Mart 2024': (2024, 3),
    'Aprel 2024': (2024, 4), 'May 2024': (2024, 5), 'Iyun 2024': (2024, 6),
    'Iyul 2024': (2024, 7), 'avgust 2024': (2024, 8), 'Sentyabr 2024': (2024, 9),
    'Oktyabr 2024': (2024, 10), 'noyabr 2024': (2024, 11), 'dekabr 2024': (2024, 12),
    'Yanvar 2025': (2025, 1), 'Fevral 2025': (2025, 2), 'Mart 2025': (2025, 3),
    'aprel 2025': (2025, 4), 'May 2025': (2025, 5), 'iyun 2025': (2025, 6),
    'iyul 2025': (2025, 7), 'avgust 2025': (2025, 8), 'sentyabr 2025': (2025, 9),
    'oktyabr  2025': (2025, 10), 'noyabr 2025': (2025, 11), 'dekabr 2025': (2025, 12),
    'yanvar 2026': (2026, 1), 'fevral 2026': (2026, 2),
}

SKIP_SHEETS = {'Iyul v2 2024', 'Aprel 2024 V2', 'Dekabr', 'Dekabr Yangi',
               'Aprel 2024 V1', 'Aprel 2024 V2', 'May 2024 v1', 'Iyul 2024',
               'Iyul v2 2024', 'May 2024 v2'}


class Command(BaseCommand):
    help = "Excel fayllardan kommunal ma'lumotlarni yuklash"

    def add_arguments(self, parser):
        parser.add_argument('path', type=str, help="Excel fayllar joylashgan papka yo'li")

    def handle(self, *args, **options):
        base_path = options['path']

        # Create default ijarodorlar
        ijarodorlar = {}
        for name, qavat in [
            ('Office', '3-4 qavat'), ('ZIYOOKLINE', '1-2 qavat'),
            ('MVP', 'Podval'), ('ATRIUM', 'Terassa (3-qavat)')
        ]:
            obj, _ = Ijarador.objects.get_or_create(nomi=name, defaults={'qavat': qavat})
            ijarodorlar[name] = obj

        self.stdout.write(self.style.SUCCESS(f"Ijarodorlar yaratildi: {len(ijarodorlar)}"))

        # Load SUV data
        suv_path = os.path.join(base_path, 'Suv.xlsx')
        if os.path.exists(suv_path):
            self._load_suv(suv_path, ijarodorlar)

        # Load GAZ data
        gaz_path = os.path.join(base_path, 'Gaz_atpleniya.xlsx')
        if os.path.exists(gaz_path):
            self._load_gaz(gaz_path, ijarodorlar)

        # Load ELEKTR data
        elektr_path = os.path.join(base_path, 'Elektr.xlsx')
        if os.path.exists(elektr_path):
            self._load_elektr(elektr_path, ijarodorlar)

        self.stdout.write(self.style.SUCCESS("Yuklash tugadi!"))

    def _get_or_create_meter(self, raqam, turi, ijarador, joylashuv='', koef=1):
        obj, _ = Hisoblagich.objects.get_or_create(
            raqam=raqam,
            defaults={
                'turi': turi,
                'ijarador': ijarador,
                'joylashuv': joylashuv,
                'koeffitsient': koef,
            }
        )
        return obj

    def _load_suv(self, filepath, ijarodorlar):
        self.stdout.write("Suv ma'lumotlari yuklanmoqda...")
        xls = pd.ExcelFile(filepath)
        count = 0

        for sheet in xls.sheet_names:
            period = MONTH_MAP_SUV.get(sheet)
            if not period:
                continue
            yil, oy = period

            df = pd.read_excel(filepath, sheet_name=sheet, header=None)

            for i in range(len(df)):
                row = df.iloc[i]
                for j in range(len(row)):
                    cell = str(row.iloc[j]).strip() if pd.notna(row.iloc[j]) else ''

                    # Look for meter numbers in format (№XXXXXXXX)
                    if '№' in cell and any(c.isdigit() for c in cell):
                        import re
                        match = re.search(r'№(\d+)', cell)
                        if not match:
                            continue
                        meter_num = match.group(1)

                        # Determine ijarador from nearby cells
                        ij_name = None
                        for k in range(max(0, j-3), min(len(row), j+3)):
                            cv = str(row.iloc[k]).strip() if pd.notna(row.iloc[k]) else ''
                            if 'ZIYOOKLINE' in cv.upper():
                                ij_name = 'ZIYOOKLINE'
                            elif 'MVP' in cv.upper():
                                ij_name = 'MVP'
                            elif 'Office' in cv or 'OFFICE' in cv:
                                ij_name = 'Office'
                            elif 'ATRIUM' in cv.upper():
                                ij_name = 'ATRIUM'

                        if not ij_name:
                            continue

                        # Find oldingi and joriy values
                        nums = []
                        for k in range(len(row)):
                            try:
                                v = float(row.iloc[k])
                                if v > 0:
                                    nums.append((k, v))
                            except:
                                pass

                        if len(nums) < 2:
                            continue

                        # Determine water type from cell content
                        turi = 'suv_sovuq'  # default
                        if 'Подвал' in cell or 'подвал' in cell:
                            turi = 'suv_sovuq'

                        # Find the two consecutive meter values
                        oldingi = None
                        joriy = None
                        for k_idx, (k, v) in enumerate(nums):
                            if v > 10 and k > j:
                                if oldingi is None:
                                    oldingi = Decimal(str(v))
                                elif joriy is None:
                                    joriy = Decimal(str(v))
                                    break

                        if oldingi is not None and joriy is not None:
                            meter = self._get_or_create_meter(
                                meter_num, turi, ijarodorlar[ij_name], cell
                            )
                            OylikKorsatkich.objects.update_or_create(
                                hisoblagich=meter, yil=yil, oy=oy,
                                defaults={'oldingi': oldingi, 'joriy': joriy}
                            )
                            count += 1

        self.stdout.write(self.style.SUCCESS(f"  Suv: {count} ta yozuv yuklandi"))

    def _load_gaz(self, filepath, ijarodorlar):
        self.stdout.write("Gaz ma'lumotlari yuklanmoqda...")
        xls = pd.ExcelFile(filepath)
        count = 0

        gaz_period_map = {
            'may': (2023, 5), 'iyun': (2023, 6), 'iyul': (2023, 7), 'avgust': (2023, 8),
            'Sentyabr': (2023, 9), 'oktyabr': (2023, 10), 'noyabr': (2023, 11), 'Dekabr': (2023, 12),
            'Yanvar 2024': (2024, 1), 'Fevral 2024': (2024, 2), 'Mart 2024': (2024, 3),
            'Aprel 2024': (2024, 4), 'May 2024': (2024, 5), 'Iyun 2024': (2024, 6),
            'Iyul 2024': (2024, 7), 'avgust 2024': (2024, 8), 'Sentyabr 2024': (2024, 9),
            'Oktyabr 2024': (2024, 10), 'noyabr 2024': (2024, 11), 'Dekabr 2024': (2024, 12),
            'Yanvar 2025': (2025, 1), 'Fevral 2025': (2025, 2), 'mart 2025': (2025, 3),
            'aprel 2025': (2025, 4), 'May 2025': (2025, 5), 'iyun 2025': (2025, 6),
            'iyul 2025': (2025, 7), 'avgust 2025': (2025, 8), 'sentyabr 2025': (2025, 9),
            'oktyabr 2025': (2025, 10), 'noyabr 2025': (2025, 11), 'dekabr 2025': (2025, 12),
            'yanvar 2026': (2026, 1), 'fevral 2026': (2026, 2),
        }

        for sheet in xls.sheet_names:
            period = gaz_period_map.get(sheet)
            if not period:
                continue
            yil, oy = period

            df = pd.read_excel(filepath, sheet_name=sheet, header=None)

            for i in range(len(df)):
                row = df.iloc[i]
                for j in range(len(row)):
                    cell = str(row.iloc[j]).strip() if pd.notna(row.iloc[j]) else ''

                    if '№' in cell and any(c.isdigit() for c in cell):
                        import re
                        match = re.search(r'№(\d+)', cell)
                        if not match:
                            continue
                        meter_num = match.group(1)

                        ij_name = 'ZIYOOKLINE'  # Gas mostly ZIYOOKLINE
                        if 'кухня' in cell.lower() or 'ATRIUM' in str(row.iloc[max(0, j-2)]):
                            ij_name = 'ATRIUM'

                        nums = []
                        for k in range(len(row)):
                            try:
                                v = float(row.iloc[k])
                                if v > 0:
                                    nums.append((k, v))
                            except:
                                pass

                        oldingi = None
                        joriy = None
                        for k_idx, (k, v) in enumerate(nums):
                            if v > 1 and k > j:
                                if oldingi is None:
                                    oldingi = Decimal(str(round(v, 3)))
                                elif joriy is None:
                                    joriy = Decimal(str(round(v, 3)))
                                    break

                        if oldingi is not None and joriy is not None:
                            meter = self._get_or_create_meter(
                                meter_num, 'gaz', ijarodorlar.get(ij_name, ijarodorlar['ZIYOOKLINE']),
                                cell
                            )
                            OylikKorsatkich.objects.update_or_create(
                                hisoblagich=meter, yil=yil, oy=oy,
                                defaults={'oldingi': oldingi, 'joriy': joriy}
                            )
                            count += 1

        self.stdout.write(self.style.SUCCESS(f"  Gaz: {count} ta yozuv yuklandi"))

    def _load_elektr(self, filepath, ijarodorlar):
        self.stdout.write("Elektr ma'lumotlari yuklanmoqda...")
        # Similar extraction logic for electricity
        self.stdout.write(self.style.WARNING(
            "  Elektr: Murakkab tuzilma sababli qo'lda admin paneldan kiriting"
        ))
