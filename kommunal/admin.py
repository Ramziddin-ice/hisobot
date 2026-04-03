from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Ijarador, Hisoblagich, OylikKorsatkich,
    Narx, IsitishMavsumi, IjarodorUlushi
)


# ===== Helpers =====
def fmt(value, digits=2):
    if value is None:
        return "0"
    return f"{float(value):,.{digits}f}"


# ===== Inlines =====
class HisoblagichInline(admin.TabularInline):
    model = Hisoblagich
    extra = 1
    fields = ['raqam', 'turi', 'joylashuv', 'koeffitsient', 'faol']


class IjarodorUlushiInline(admin.TabularInline):
    model = IjarodorUlushi
    extra = 0
    fields = ['isitish_foiz', 'izoh']


class OylikKorsatkichInline(admin.TabularInline):
    model = OylikKorsatkich
    extra = 0
    fields = ['yil', 'oy', 'oldingi', 'joriy', 'hisoblangan_farq', 'hisoblangan_sarfi']
    readonly_fields = ['hisoblangan_farq', 'hisoblangan_sarfi']

    def hisoblangan_farq(self, obj):
        return fmt(obj.farq, 3) if obj.pk else "-"
    hisoblangan_farq.short_description = "Farq"

    def hisoblangan_sarfi(self, obj):
        return fmt(obj.sarfi, 2) if obj.pk else "-"
    hisoblangan_sarfi.short_description = "Sarfi"


# ===== ModelAdmins =====
@admin.register(Ijarador)
class IjarodorAdmin(admin.ModelAdmin):
    list_display = ['nomi', 'qavat', 'hisoblagich_soni', 'faol']
    list_filter = ['faol']
    search_fields = ['nomi']
    inlines = [HisoblagichInline, IjarodorUlushiInline]

    def hisoblagich_soni(self, obj):
        return obj.hisoblagichlar.count()
    hisoblagich_soni.short_description = "Hisoblagichlar soni"


@admin.register(Hisoblagich)
class HisoblagichAdmin(admin.ModelAdmin):
    list_display = ['raqam', 'turi_badge', 'ijarador', 'joylashuv', 'koeffitsient', 'faol']
    list_filter = ['turi', 'ijarador', 'faol']
    search_fields = ['raqam', 'ijarador__nomi']
    inlines = [OylikKorsatkichInline]

    def turi_badge(self, obj):
        colors = {
            'suv_issiq': '#e74c3c',
            'suv_sovuq': '#3498db',
            'gaz': '#e67e22',
            'elektr': '#f1c40f',
        }
        color = colors.get(obj.turi, '#95a5a6')

        return format_html(
            '<span style="background:{}; color:white; padding:3px 8px; border-radius:4px;">{}</span>',
            color,
            obj.get_turi_display()
        )
    turi_badge.short_description = "Turi"


@admin.register(OylikKorsatkich)
class OylikKorsatkichAdmin(admin.ModelAdmin):
    list_display = [
        'davr_display', 'hisoblagich', 'ijarador_nomi', 'turi_badge',
        'oldingi', 'joriy', 'farq_display', 'sarfi_display'
    ]

    list_filter = ['yil', 'oy', 'hisoblagich__turi', 'hisoblagich__ijarador']
    search_fields = ['hisoblagich__raqam', 'hisoblagich__ijarador__nomi']
    ordering = ['-yil', '-oy']
    list_per_page = 50

    def davr_display(self, obj):
        return f"{obj.get_oy_display()} {obj.yil}"
    davr_display.short_description = "Davr"
    davr_display.admin_order_field = 'yil'

    def ijarador_nomi(self, obj):
        return obj.hisoblagich.ijarador.nomi
    ijarador_nomi.short_description = "Ijarador"

    def turi_badge(self, obj):
        colors = {
            'suv_issiq': '#e74c3c',
            'suv_sovuq': '#3498db',
            'gaz': '#e67e22',
            'elektr': '#f1c40f',
        }
        color = colors.get(obj.hisoblagich.turi, '#95a5a6')

        return format_html(
            '<span style="background:{}; color:white; padding:3px 8px; border-radius:4px;">{}</span>',
            color,
            obj.hisoblagich.get_turi_display()
        )
    turi_badge.short_description = "Turi"

    # ✅ FIXED
    def farq_display(self, obj):
        v = obj.farq
        color = 'red' if v < 0 else 'green'
        return format_html(
            '<span style="color:{}">{}</span>',
            color,
            fmt(v, 3)
        )
    farq_display.short_description = "Farq"

    # ✅ FIXED
    def sarfi_display(self, obj):
        return format_html(
            '<b>{}</b>',
            fmt(obj.sarfi, 2)
        )
    sarfi_display.short_description = "Sarfi"


@admin.register(Narx)
class NarxAdmin(admin.ModelAdmin):
    list_display = ['resurs', 'davr_display', 'narx_display']
    list_filter = ['resurs', 'yil']
    ordering = ['-yil', '-oy']

    def davr_display(self, obj):
        return f"{obj.get_oy_display()} {obj.yil}"
    davr_display.short_description = "Davr"

    # ✅ FIXED
    def narx_display(self, obj):
        return format_html(
            "<b>{}</b> so'm",
            fmt(obj.narx, 0)
        )
    narx_display.short_description = "Narx"


@admin.register(IsitishMavsumi)
class IsitishMavsumiAdmin(admin.ModelAdmin):
    list_display = ['davr_display', 'isitish_foiz', 'issiq_suv_foiz']
    list_filter = ['yil']
    ordering = ['-yil', '-oy']

    def davr_display(self, obj):
        return f"{obj.get_oy_display()} {obj.yil}"
    davr_display.short_description = "Davr"


@admin.register(IjarodorUlushi)
class IjarodorUlushiAdmin(admin.ModelAdmin):
    list_display = ['ijarador', 'isitish_foiz', 'izoh']
    list_filter = ['ijarador']