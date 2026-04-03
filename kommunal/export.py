import io
from decimal import Decimal
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from .models import OylikKorsatkich, Narx, Ijarador, IsitishMavsumi, MONTH_CHOICES


MONTH_NAMES = dict(MONTH_CHOICES)
HEADER_FONT = Font(bold=True, color='FFFFFF', size=11, name='Arial')
HEADER_FILL = PatternFill('solid', fgColor='2F5496')
SUB_FILL = PatternFill('solid', fgColor='D6E4F0')
SUB_FONT = Font(bold=True, size=10, name='Arial')
DATA_FONT = Font(size=10, name='Arial')
TOTAL_FILL = PatternFill('solid', fgColor='FFF2CC')
TOTAL_FONT = Font(bold=True, size=10, name='Arial')
BORDER = Border(
    left=Side(style='thin'), right=Side(style='thin'),
    top=Side(style='thin'), bottom=Side(style='thin')
)
NUM_FMT = '#,##0.00'
MONEY_FMT = '#,##0'


def style_row(ws, row, cols, is_header=False, is_total=False):
    for c in range(1, cols + 1):
        cell = ws.cell(row=row, column=c)
        cell.border = BORDER
        cell.alignment = Alignment(horizontal='center' if c > 1 else 'left',
                                    vertical='center', wrap_text=True)
        if is_header:
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
        elif is_total:
            cell.font = TOTAL_FONT
            cell.fill = TOTAL_FILL
        else:
            cell.font = DATA_FONT


def get_periods(yil_from=None, yil_to=None):
    """Bazadagi barcha davrlarni tartib bilan qaytaradi"""
    qs = OylikKorsatkich.objects.values_list('yil', 'oy').distinct().order_by('yil', 'oy')
    if yil_from:
        qs = qs.filter(yil__gte=yil_from)
    if yil_to:
        qs = qs.filter(yil__lte=yil_to)
    return list(qs)


def generate_full_report(yil_from=None, yil_to=None):
    """Barcha resurslar bo'yicha to'liq Excel hisobot"""
    wb = Workbook()
    periods = get_periods(yil_from, yil_to)

    if not periods:
        ws = wb.active
        ws.title = "Bo'sh"
        ws['A1'] = "Ma'lumot topilmadi. Avval ko'rsatkichlarni kiriting."
        return wb

    _build_umumiy_sheet(wb, periods)
    _build_resurs_sheet(wb, periods, 'elektr', 'Elektr energiya', 'FFC000', 'kVt/soat')
    _build_resurs_sheet(wb, periods, 'gaz', 'Gaz', 'FF0000', 'm³')
    _build_resurs_sheet(wb, periods, 'suv_sovuq', 'Sovuq suv', '0070C0', 'm³')
    _build_resurs_sheet(wb, periods, 'suv_issiq', 'Issiq suv', 'C00000', 'm³')
    _build_ijarador_sheet(wb, periods)

    # Remove default empty sheet if exists
    if 'Sheet' in wb.sheetnames:
        del wb['Sheet']

    return wb


def _get_resurs_data(periods, turi):
    """Berilgan resurs turi uchun oylik yig'ma ma'lumotlar"""
    data = {}
    for yil, oy in periods:
        records = OylikKorsatkich.objects.filter(
            yil=yil, oy=oy, hisoblagich__turi=turi, hisoblagich__faol=True
        ).select_related('hisoblagich', 'hisoblagich__ijarador')

        total_sarfi = Decimal('0')
        by_ijarador = {}

        for rec in records:
            sarfi = rec.sarfi
            total_sarfi += sarfi
            ij_name = rec.hisoblagich.ijarador.nomi
            by_ijarador[ij_name] = by_ijarador.get(ij_name, Decimal('0')) + sarfi

        narx_obj = Narx.objects.filter(resurs=turi, yil=yil, oy=oy).first()
        narx_val = narx_obj.narx if narx_obj else Decimal('0')
        stoimost = total_sarfi * narx_val

        data[(yil, oy)] = {
            'total': total_sarfi,
            'narx': narx_val,
            'stoimost': stoimost,
            'by_ijarador': by_ijarador,
        }
    return data


def _build_umumiy_sheet(wb, periods):
    """Umumiy xarajatlar yig'ma jadvali"""
    ws = wb.active
    ws.title = "Umumiy xarajatlar"
    ws.sheet_properties.tabColor = "2F5496"

    ws.merge_cells('A1:F1')
    ws['A1'] = "KOMMUNAL XARAJATLAR YIG'MASI"
    ws['A1'].font = Font(bold=True, size=14, name='Arial', color='2F5496')
    ws['A1'].alignment = Alignment(horizontal='center')

    headers = ['Davr', 'Elektr\n(so\'m)', 'Gaz\n(so\'m)', 'Sovuq suv\n(so\'m)',
               'Issiq suv\n(so\'m)', 'Jami\n(so\'m)']
    for c, h in enumerate(headers, 1):
        ws.cell(row=3, column=c, value=h)
    style_row(ws, 3, 6, is_header=True)
    ws.row_dimensions[3].height = 35

    resurs_types = ['elektr', 'gaz', 'suv_sovuq', 'suv_issiq']
    all_data = {}
    for rt in resurs_types:
        all_data[rt] = _get_resurs_data(periods, rt)

    for r, (yil, oy) in enumerate(periods, 4):
        period_name = f"{MONTH_NAMES[oy]} {yil}"
        ws.cell(row=r, column=1, value=period_name)

        for col_idx, rt in enumerate(resurs_types, 2):
            d = all_data[rt].get((yil, oy), {})
            ws.cell(row=r, column=col_idx, value=float(d.get('stoimost', 0)))
            ws.cell(row=r, column=col_idx).number_format = MONEY_FMT

        # Jami formula
        ws.cell(row=r, column=6).value = f'=SUM(B{r}:E{r})'
        ws.cell(row=r, column=6).number_format = MONEY_FMT
        style_row(ws, r, 6)

    # Total row
    tr = 4 + len(periods)
    ws.cell(row=tr, column=1, value='JAMI')
    for c in range(2, 7):
        col_letter = get_column_letter(c)
        ws.cell(row=tr, column=c).value = f'=SUM({col_letter}4:{col_letter}{tr - 1})'
        ws.cell(row=tr, column=c).number_format = MONEY_FMT
    style_row(ws, tr, 6, is_total=True)

    ws.column_dimensions['A'].width = 16
    for c in range(2, 7):
        ws.column_dimensions[get_column_letter(c)].width = 20
    ws.freeze_panes = 'A4'


def _build_resurs_sheet(wb, periods, turi, title, tab_color, unit):
    """Alohida resurs turi uchun sheet"""
    ws = wb.create_sheet(title)
    ws.sheet_properties.tabColor = tab_color

    ijarodorlar = list(Ijarador.objects.filter(
        hisoblagichlar__turi=turi, faol=True
    ).distinct().order_by('tartib', 'nomi'))

    ws.merge_cells(f'A1:{get_column_letter(5 + len(ijarodorlar))}1')
    ws['A1'] = f"{title.upper()} — BATAFSIL HISOBOT"
    ws['A1'].font = Font(bold=True, size=14, name='Arial', color='2F5496')
    ws['A1'].alignment = Alignment(horizontal='center')

    headers = ['Davr', f'Jami sarfi\n({unit})', 'Narx\n(so\'m)', f'Stoimost\n(so\'m)']
    for ij in ijarodorlar:
        headers.append(f'{ij.nomi}\n({unit})')

    num_cols = len(headers)
    for c, h in enumerate(headers, 1):
        ws.cell(row=3, column=c, value=h)
    style_row(ws, 3, num_cols, is_header=True)
    ws.row_dimensions[3].height = 40

    data = _get_resurs_data(periods, turi)

    for r, (yil, oy) in enumerate(periods, 4):
        period_name = f"{MONTH_NAMES[oy]} {yil}"
        d = data.get((yil, oy), {})

        ws.cell(row=r, column=1, value=period_name)
        ws.cell(row=r, column=2, value=float(d.get('total', 0)))
        ws.cell(row=r, column=2).number_format = NUM_FMT
        ws.cell(row=r, column=3, value=float(d.get('narx', 0)))
        ws.cell(row=r, column=3).number_format = MONEY_FMT
        ws.cell(row=r, column=4, value=float(d.get('stoimost', 0)))
        ws.cell(row=r, column=4).number_format = MONEY_FMT

        by_ij = d.get('by_ijarador', {})
        for col_idx, ij in enumerate(ijarodorlar, 5):
            val = float(by_ij.get(ij.nomi, 0))
            ws.cell(row=r, column=col_idx, value=val)
            ws.cell(row=r, column=col_idx).number_format = NUM_FMT

        style_row(ws, r, num_cols)

    # Total row
    tr = 4 + len(periods)
    ws.cell(row=tr, column=1, value='JAMI')
    for c in range(2, num_cols + 1):
        col_letter = get_column_letter(c)
        if c == 3:  # narx ustunida o'rtacha
            ws.cell(row=tr, column=c).value = f'=AVERAGE({col_letter}4:{col_letter}{tr - 1})'
        else:
            ws.cell(row=tr, column=c).value = f'=SUM({col_letter}4:{col_letter}{tr - 1})'
        ws.cell(row=tr, column=c).number_format = MONEY_FMT if c in [3, 4] else NUM_FMT
    style_row(ws, tr, num_cols, is_total=True)

    ws.column_dimensions['A'].width = 16
    for c in range(2, num_cols + 1):
        ws.column_dimensions[get_column_letter(c)].width = 18
    ws.freeze_panes = 'A4'


def _build_ijarador_sheet(wb, periods):
    """Ijarodorlar bo'yicha umumiy xarajatlar"""
    ws = wb.create_sheet("Ijarodorlar bo'yicha")
    ws.sheet_properties.tabColor = "70AD47"

    ijarodorlar = list(Ijarador.objects.filter(faol=True).order_by('tartib', 'nomi'))

    ws.merge_cells(f'A1:{get_column_letter(1 + len(ijarodorlar) + 1)}1')
    ws['A1'] = "IJARODORLAR BO'YICHA XARAJATLAR"
    ws['A1'].font = Font(bold=True, size=14, name='Arial', color='2F5496')
    ws['A1'].alignment = Alignment(horizontal='center')

    headers = ['Davr']
    for ij in ijarodorlar:
        headers.append(f'{ij.nomi}\n(so\'m)')
    headers.append('Jami\n(so\'m)')

    num_cols = len(headers)
    for c, h in enumerate(headers, 1):
        ws.cell(row=3, column=c, value=h)
    style_row(ws, 3, num_cols, is_header=True)
    ws.row_dimensions[3].height = 35

    for r, (yil, oy) in enumerate(periods, 4):
        period_name = f"{MONTH_NAMES[oy]} {yil}"
        ws.cell(row=r, column=1, value=period_name)

        for col_idx, ij in enumerate(ijarodorlar, 2):
            records = OylikKorsatkich.objects.filter(
                yil=yil, oy=oy, hisoblagich__ijarador=ij, hisoblagich__faol=True
            ).select_related('hisoblagich')

            total_cost = Decimal('0')
            for rec in records:
                narx_obj = Narx.objects.filter(
                    resurs=rec.hisoblagich.turi, yil=yil, oy=oy
                ).first()
                if narx_obj:
                    total_cost += rec.sarfi * narx_obj.narx

            ws.cell(row=r, column=col_idx, value=float(total_cost))
            ws.cell(row=r, column=col_idx).number_format = MONEY_FMT

        # Jami formula
        last_col = 1 + len(ijarodorlar) + 1
        ws.cell(row=r, column=last_col).value = f'=SUM(B{r}:{get_column_letter(last_col - 1)}{r})'
        ws.cell(row=r, column=last_col).number_format = MONEY_FMT
        style_row(ws, r, num_cols)

    # Total row
    tr = 4 + len(periods)
    ws.cell(row=tr, column=1, value='JAMI')
    for c in range(2, num_cols + 1):
        col_letter = get_column_letter(c)
        ws.cell(row=tr, column=c).value = f'=SUM({col_letter}4:{col_letter}{tr - 1})'
        ws.cell(row=tr, column=c).number_format = MONEY_FMT
    style_row(ws, tr, num_cols, is_total=True)

    ws.column_dimensions['A'].width = 16
    for c in range(2, num_cols + 1):
        ws.column_dimensions[get_column_letter(c)].width = 22
    ws.freeze_panes = 'A4'


def workbook_to_bytes(wb):
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()
