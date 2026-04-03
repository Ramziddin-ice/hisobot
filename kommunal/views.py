from django.http import HttpResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.db.models import Sum, F, DecimalField
from django.db.models.functions import Coalesce
from decimal import Decimal
from .models import OylikKorsatkich, Narx, Ijarador, MONTH_CHOICES
from .export import generate_full_report, workbook_to_bytes


MONTH_NAMES = dict(MONTH_CHOICES)


@staff_member_required
def export_excel(request):
    """Excel hisobot yuklab olish"""
    yil_from = request.GET.get('yil_from')
    yil_to = request.GET.get('yil_to')

    yil_from = int(yil_from) if yil_from else None
    yil_to = int(yil_to) if yil_to else None

    wb = generate_full_report(yil_from, yil_to)
    content = workbook_to_bytes(wb)

    response = HttpResponse(
        content,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = 'Kommunal_Hisobot'
    if yil_from:
        filename += f'_{yil_from}'
    if yil_to and yil_to != yil_from:
        filename += f'-{yil_to}'
    filename += '.xlsx'

    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@staff_member_required
def dashboard(request):
    """Bosh sahifa — umumiy statistika"""
    yillar = OylikKorsatkich.objects.values_list('yil', flat=True).distinct().order_by('yil')
    yil = request.GET.get('yil')
    if yil:
        yil = int(yil)
    elif yillar.exists():
        yil = yillar.last()

    stats = []
    if yil:
        for oy_num in range(1, 13):
            records = OylikKorsatkich.objects.filter(
                yil=yil, oy=oy_num, hisoblagich__faol=True
            ).select_related('hisoblagich')

            if not records.exists():
                continue

            oy_data = {'oy': MONTH_NAMES[oy_num], 'elektr': 0, 'gaz': 0,
                       'suv_sovuq': 0, 'suv_issiq': 0, 'jami': 0}

            for rec in records:
                turi = rec.hisoblagich.turi
                sarfi = float(rec.sarfi)
                narx_obj = Narx.objects.filter(resurs=turi, yil=yil, oy=oy_num).first()
                narx_val = float(narx_obj.narx) if narx_obj else 0
                cost = sarfi * narx_val

                if turi in oy_data:
                    oy_data[turi] += cost

            oy_data['jami'] = oy_data['elektr'] + oy_data['gaz'] + oy_data['suv_sovuq'] + oy_data['suv_issiq']
            oy_data['suv_jami'] = oy_data['suv_sovuq'] + oy_data['suv_issiq']
            stats.append(oy_data)

    context = {
        'yillar': yillar,
        'tanlangan_yil': yil,
        'stats': stats,
    }
    return render(request, 'kommunal/dashboard.html', context)
