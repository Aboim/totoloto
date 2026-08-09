import flet as ft


def build_ball(number, bg_color, text_color, is_bonus=False):
    size = 32 if is_bonus else 42
    return ft.Container(
        content=ft.Text(
            str(number),
            size=14 if is_bonus else 18,
            weight=ft.FontWeight.BOLD,
            color=text_color,
            text_align=ft.TextAlign.CENTER,
        ),
        width=size,
        height=size,
        bgcolor=bg_color,
        border_radius=size // 2,
        alignment=ft.Alignment(0, 0),
        tooltip="Bonus" if is_bonus else None,
    )
