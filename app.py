import math
import os
import random
import threading
import flet as ft
from totoloto_engine import TotolotoEngine
from config import GOLD, NAVY, NAVY_LIGHT, RED, GREEN, APP_TITLE, VERSION
from src.ui.widgets import build_ball


class TotolotoApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.engine = TotolotoEngine()
        self.init_page()

    def init_page(self):
        self.page.title = APP_TITLE
        self.page.theme_mode = ft.ThemeMode.DARK
        self.page.bgcolor = NAVY
        self.page.padding = 30
        self.page.window_maximized = True

        self.sidebar = self.build_sidebar()
        self.main_content = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=20)

        self.page.add(
            ft.Row(
                [
                    ft.Container(self.sidebar, width=100),
                    ft.VerticalDivider(width=1, color=ft.Colors.WHITE10),
                    self.main_content,
                ],
                expand=True,
            )
        )
        self.page.update()
        self.show_dashboard()

    def build_sidebar(self):
        return ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=100,
            min_extended_width=200,
            bgcolor=NAVY,
            group_alignment=-0.9,
            destinations=[
                ft.NavigationRailDestination(
                    icon=ft.Icons.DASHBOARD,
                    selected_icon=ft.Icons.DASHBOARD,
                    label="Dashboard",
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.INSERT_CHART,
                    selected_icon=ft.Icons.INSERT_CHART,
                    label="Estatisticas",
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.HISTORY,
                    selected_icon=ft.Icons.HISTORY,
                    label="Historico",
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.SETTINGS,
                    selected_icon=ft.Icons.SETTINGS,
                    label="Definicoes",
                ),
            ],
            on_change=self.handle_nav_change,
        )

    def handle_nav_change(self, e):
        idx = e.control.selected_index
        if idx == 0:
            self.show_dashboard()
        elif idx == 1:
            self.show_stats()
        elif idx == 2:
            self.show_history()
        elif idx == 3:
            self.show_settings()

    # ====================================================================
    #  DASHBOARD
    # ====================================================================

    def show_dashboard(self):
        self.main_content.controls.clear()
        self.main_content.controls.append(
            ft.Row([
                ft.Text("TOTOLOTO", size=32, weight=ft.FontWeight.BOLD, color=GOLD),
                ft.IconButton(
                    icon=ft.Icons.REFRESH,
                    on_click=self.refresh_data,
                    icon_color=GOLD,
                ),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        )
        self.main_content.controls.append(
            ft.Row([
                ft.ProgressRing(color=GOLD, width=24, height=24),
                ft.Text("A carregar dados...", color=GOLD, size=16),
            ], spacing=10)
        )
        self.page.update()
        threading.Thread(target=self.load_dashboard_data, daemon=True).start()

    def load_dashboard_data(self):
        latest = self.engine.get_latest_result() or {
            "date": "Offline",
            "numbers": ["?"] * 5,
            "bonus": "?",
        }

        latest_card = ft.Container(
            content=ft.Column([
                ft.Text(
                    f"ULTIMO RESULTADO ({latest.get('date', '')})",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Row([
                    *[
                        build_ball(n, GOLD, NAVY)
                        for n in latest.get("numbers", ["?"] * 5)
                    ],
                    ft.VerticalDivider(width=20, color=ft.Colors.TRANSPARENT),
                    build_ball(
                        latest.get("bonus", "?"), RED, ft.Colors.WHITE, is_bonus=True
                    ),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ]),
            padding=30,
            bgcolor=NAVY_LIGHT,
            border_radius=20,
            margin=ft.margin.Margin(bottom=20),
        )

        header = self.main_content.controls[0]
        self.main_content.controls.clear()
        self.main_content.controls.append(header)
        self.main_content.controls.append(
            ft.Container(
                content=ft.Column([
                    ft.Text("TOTOLOTO", size=48, weight=ft.FontWeight.BOLD, color=GOLD),
                    ft.Text("5 Numeros (1-49) + 1 Bonus (1-13)", size=18,
                            color=ft.Colors.WHITE70),
                ]),
                padding=40,
                border_radius=24,
                bgcolor=NAVY_LIGHT,
                border=ft.Border.all(1, ft.Colors.WHITE10),
                margin=ft.margin.Margin(bottom=20),
            )
        )
        self.main_content.controls.append(latest_card)
        self.main_content.controls.append(self.build_generator_panel())
        self.page.update()

    def build_generator_panel(self):
        gen_state = {"n_bets": 1}

        results_container = ft.Column(spacing=5)
        cost_text = ft.Text("", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)

        def update_cost():
            cost_text.value = f"Custo: {gen_state['n_bets']} x 1,00 = {gen_state['n_bets']:.2f}"
            self.page.update()

        def key_stats_text(nums):
            n_par = sum(1 for n in nums if n % 2 == 0)
            n_impar = 5 - n_par
            n_alto = sum(1 for n in nums if n > 25)
            n_baixo = 5 - n_alto
            soma = sum(nums)
            gaps = [nums[i + 1] - nums[i] for i in range(4)]
            avg_g = sum(gaps) / 4 if gaps else 0
            return f"P/I:{n_par}/{n_impar}  A/B:{n_alto}/{n_baixo}  Sum:{soma}  G:{avg_g:.0f}"

        def on_generate(_=None):
            results_container.controls.clear()
            bets = self.engine.generate_most_probable_keys(n_bets=gen_state["n_bets"])
            for i, (nums, bonus) in enumerate(bets, 1):
                ks = key_stats_text(nums)
                pat_score = self.engine._score_key_patterns(nums)
                pct = round(pat_score * 100)
                bar_color = (
                    ft.Colors.GREEN_400
                    if pct > 65
                    else GOLD if pct > 45 else ft.Colors.ORANGE_400
                )
                results_container.controls.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Text(f"Aposta {i}", size=13, weight=ft.FontWeight.BOLD, color=GOLD),
                                ft.Container(
                                    content=ft.Text(f"{pct}%", size=9, weight=ft.FontWeight.BOLD),
                                    padding=ft.padding.Padding(4, 2, 4, 2),
                                    bgcolor=bar_color,
                                    border_radius=6,
                                ),
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            ft.Row(
                                [build_ball(n, GOLD, NAVY) for n in nums]
                                + [ft.Container(width=12)]
                                + [build_ball(bonus[0], RED, ft.Colors.WHITE, is_bonus=True)],
                                spacing=5,
                                scale=0.70,
                            ),
                            ft.Text(ks, size=9, color=ft.Colors.WHITE38),
                        ], spacing=1, tight=True),
                        padding=10,
                        bgcolor=ft.Colors.WHITE10,
                        border_radius=12,
                        margin=ft.margin.Margin(bottom=6),
                    )
                )
            self.page.update()

        drop_bets = ft.Dropdown(
            value="1",
            options=[
                ft.dropdown.Option(str(i), f"{i} aposta{'s' if i > 1 else ''}")
                for i in range(1, 11)
            ],
            on_select=lambda e: (
                gen_state.update({"n_bets": int(e.control.value)}),
                update_cost(),
            ),
            width=120,
            bgcolor=NAVY_LIGHT,
            border_color=ft.Colors.WHITE10,
            text_size=13,
            dense=True,
            height=36,
        )

        btn_generate = ft.FilledButton(
            "Gerar Chaves",
            icon=ft.Icons.AUTO_AWESOME,
            style=ft.ButtonStyle(
                bgcolor=GOLD,
                color=NAVY,
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.padding.Padding(14, 10, 14, 10),
            ),
            on_click=on_generate,
        )

        update_cost()
        on_generate()

        return ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Text("GERADOR INTELIGENTE", size=18, weight=ft.FontWeight.BOLD, color=GOLD),
                    ft.Text("Probabilidade estatistica", size=12, color=ft.Colors.WHITE38),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Divider(height=8, color=ft.Colors.TRANSPARENT),
                ft.Row([
                    ft.Column([ft.Text("No Apostas:", size=11, color=ft.Colors.WHITE38), drop_bets]),
                    btn_generate,
                ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Row([cost_text], spacing=20),
                ft.Divider(height=10, color=ft.Colors.WHITE10),
                ft.Container(
                    content=ft.Column(
                        [results_container],
                        scroll=ft.ScrollMode.AUTO,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    height=300,
                ),
            ]),
            padding=25,
            bgcolor=NAVY_LIGHT,
            border_radius=20,
            margin=ft.margin.Margin(bottom=20),
        )

    # ====================================================================
    #  STATISTICS
    # ====================================================================

    def show_stats(self):
        self.main_content.controls.clear()
        self.main_content.controls.append(
            ft.Row([
                ft.Text("ANALISE ESTATISTICA", size=32, weight=ft.FontWeight.BOLD, color=GOLD),
                ft.Text("Dados historicos", color=ft.Colors.WHITE38),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        )

        stats = self.engine.get_detailed_stats()
        if not stats:
            self.main_content.controls.append(
                ft.Text("Carregue os dados primeiro nas definicoes.", color=ft.Colors.RED_400)
            )
            self.page.update()
            return

        advanced = self.engine.get_advanced_stats()

        def build_stat_section(title, data, color, icon_label):
            items = []
            for val, freq in data:
                items.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Text(f"{val:02d}", size=20, weight=ft.FontWeight.BOLD, color=color),
                            ft.Text(f"{freq}x", size=12, color=ft.Colors.WHITE54),
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=15,
                        bgcolor=ft.Colors.WHITE10,
                        border_radius=12,
                        width=70,
                    )
                )
            return ft.Container(
                content=ft.Column([
                    ft.Row([ft.Icon(icon_label, color=color), ft.Text(title, size=18, weight=ft.FontWeight.BOLD)], spacing=10),
                    ft.Row(items, spacing=10, scroll=ft.ScrollMode.AUTO),
                ]),
                padding=20,
                bgcolor=NAVY_LIGHT,
                border_radius=20,
            )

        def build_probability_grid(data_dict, title, color):
            items = sorted(data_dict.items(), key=lambda x: x[1], reverse=True)
            rows = []
            for i in range(0, len(items), 10):
                chunk = items[i : i + 10]
                row_items = []
                for num, prob in chunk:
                    prob_pct = round(prob) if prob > 1 else round(prob, 1)
                    bar_len = max(2, int(prob_pct / 2))
                    row_items.append(
                        ft.Container(
                            content=ft.Column([
                                ft.Text(f"{num:02d}", size=14, weight=ft.FontWeight.BOLD, color=color),
                                ft.Container(height=3, width=bar_len, bgcolor=color, border_radius=2),
                                ft.Text(f"{prob_pct}%", size=9, color=ft.Colors.WHITE54),
                            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=3),
                            padding=6,
                            bgcolor=ft.Colors.WHITE10,
                            border_radius=8,
                            width=58,
                        )
                    )
                rows.append(ft.Row(row_items, spacing=4, alignment=ft.MainAxisAlignment.CENTER))
            return ft.Container(
                content=ft.Column([
                    ft.Row([ft.Icon(ft.Icons.PERCENT, color=color), ft.Text(title, size=18, weight=ft.FontWeight.BOLD)], spacing=10),
                    ft.Column(rows, spacing=6),
                ]),
                padding=20,
                bgcolor=NAVY_LIGHT,
                border_radius=20,
            )

        def build_info_card(title, items, color):
            rows = [
                ft.Row([
                    ft.Text(lbl, size=12, color=ft.Colors.WHITE54),
                    ft.Text(str(val), size=14, weight=ft.FontWeight.BOLD, color=color),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                for lbl, val in items
            ]
            return ft.Container(
                content=ft.Column([
                    ft.Text(title, size=16, weight=ft.FontWeight.BOLD, color=color),
                    ft.Divider(height=8, color=ft.Colors.TRANSPARENT),
                    ft.Column(rows, spacing=6),
                ]),
                padding=20,
                bgcolor=NAVY_LIGHT,
                border_radius=20,
            )

        tab_content = ft.Column(expand=True)
        sub_tab_row = ft.Row(spacing=10)
        sub_btns = []

        def highlight_btn(active_idx):
            for i, btn in enumerate(sub_btns):
                btn.style = ft.ButtonStyle(
                    bgcolor=GOLD if i == active_idx else ft.Colors.WHITE10,
                    color=NAVY if i == active_idx else ft.Colors.WHITE,
                )

        def switch_tab(tab_index):
            tab_content.controls.clear()
            parts = []

            if tab_index == 0:
                parts = [
                    build_stat_section("MAIS FREQUENTES (HOT)", stats["hot"]["nums"], GOLD, ft.Icons.LOCAL_FIRE_DEPARTMENT),
                    build_stat_section("MENOS FREQUENTES (COLD)", stats["cold"]["nums"], RED, ft.Icons.AC_UNIT),
                    build_stat_section("MAIS ATRASADOS", stats["overdue"]["nums"], ft.Colors.ORANGE_400, ft.Icons.TIMER),
                    build_stat_section("BONUS FREQUENTES", stats["hot"]["bonus"], GREEN, ft.Icons.STAR),
                ]
            elif tab_index == 1:
                probs = stats.get("probabilities")
                if probs:
                    parts = [
                        build_probability_grid(probs["nums"], "PROBABILIDADE NUMEROS", GOLD),
                        build_probability_grid(probs["bonus"], "PROBABILIDADE BONUS", GREEN),
                    ]
            elif tab_index == 2 and advanced:
                parts = [
                    build_info_card("SOMA TOTAL (5 NUMEROS)", [
                        ("Minima", advanced["soma"]["min"]),
                        ("Maxima", advanced["soma"]["max"]),
                        ("Media", f"{advanced['soma']['mean']:,.1f}"),
                        ("Mediana", advanced["soma"]["median"]),
                        ("Desvio Padrao", advanced["soma"]["std"]),
                    ], GOLD),
                    build_info_card("INTERVALOS DELTA", [
                        (f"Delta {i+1}", advanced["delta"]["avg_delta_per_position"][i])
                        for i in range(min(4, len(advanced["delta"]["avg_delta_per_position"])))
                    ] + [
                        ("Delta Medio Global", advanced["delta"]["overall_avg_delta"]),
                    ], RED),
                    build_info_card("REPETICOES", [
                        ("Media repeticoes", advanced["repetitions"]["avg_repeat"]),
                        ("% sem repeticoes", f"{advanced['repetitions']['pct_zero_repeat']}%"),
                    ], GREEN),
                ]

            tab_content.controls.append(
                ft.Column(parts, spacing=20, scroll=ft.ScrollMode.AUTO)
                if parts
                else ft.Text("Sem dados.", color=ft.Colors.WHITE38)
            )
            highlight_btn(tab_index)
            self.page.update()

        for i, lbl in enumerate(["FREQUENCIAS", "PROBABILIDADES", "PADROES"]):
            btn = ft.FilledButton(lbl, on_click=lambda _, idx=i: switch_tab(idx))
            sub_btns.append(btn)
            sub_tab_row.controls.append(btn)

        self.main_content.controls.append(sub_tab_row)
        self.main_content.controls.append(tab_content)
        switch_tab(0)
        self.page.update()

    # ====================================================================
    #  HISTORY
    # ====================================================================

    def show_history(self):
        self.main_content.controls.clear()
        self.main_content.controls.append(
            ft.Text("HISTORICO", size=32, weight=ft.FontWeight.BOLD, color=GOLD)
        )
        self.main_content.controls.append(ft.Text("Ultimos 100 resultados", color=ft.Colors.WHITE38))
        self.main_content.controls.append(ft.ProgressRing(color=GOLD))
        self.page.update()
        threading.Thread(target=self.load_history, daemon=True).start()

    def load_history(self):
        try:
            df = self.engine.get_history(100)
        except Exception:
            self.main_content.controls.clear()
            self.main_content.controls.append(
                ft.Text("HISTORICO", size=32, weight=ft.FontWeight.BOLD, color=GOLD)
            )
            self.main_content.controls.append(
                ft.Text("Sem dados. Atualiza a base de dados nas definicoes.", color=ft.Colors.RED_400)
            )
            self.page.update()
            return

        rows = []
        for idx, (_, row) in enumerate(df.iterrows()):
            rows.append(
                ft.Container(
                    content=ft.Row([
                        ft.Text(row["date_text"], size=11, color=ft.Colors.WHITE54, width=90),
                        ft.Row([
                            build_ball(row["n1"], GOLD, NAVY),
                            build_ball(row["n2"], GOLD, NAVY),
                            build_ball(row["n3"], GOLD, NAVY),
                            build_ball(row["n4"], GOLD, NAVY),
                            build_ball(row["n5"], GOLD, NAVY),
                        ], spacing=4, scale=0.6),
                        build_ball(row["bonus"], RED, ft.Colors.WHITE, is_bonus=True),
                    ], spacing=15, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    padding=10,
                    bgcolor=ft.Colors.WHITE10 if idx % 2 == 0 else ft.Colors.TRANSPARENT,
                    border_radius=10,
                    margin=ft.margin.Margin(bottom=2),
                )
            )

        self.main_content.controls.clear()
        self.main_content.controls.append(
            ft.Text("HISTORICO", size=32, weight=ft.FontWeight.BOLD, color=GOLD)
        )
        self.main_content.controls.append(
            ft.Text(f"{len(df)} resultados", color=ft.Colors.WHITE38)
        )
        self.main_content.controls.append(
            ft.Container(
                content=ft.Column(rows, spacing=0, scroll=ft.ScrollMode.AUTO),
                padding=20,
                bgcolor=NAVY_LIGHT,
                border_radius=20,
                height=600,
            )
        )
        self.page.update()

    # ====================================================================
    #  SETTINGS
    # ====================================================================

    def show_settings(self):
        self.main_content.controls.clear()
        self.main_content.controls.append(
            ft.Text("DEFINICOES", size=32, weight=ft.FontWeight.BOLD, color=GOLD)
        )

        self.main_content.controls.append(
            ft.Container(
                content=ft.Column([
                    ft.Text("Gestao de Dados", size=20, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Base de Dados: " + os.path.abspath(self.engine.DB_PATH),
                        size=12,
                        color=ft.Colors.WHITE70,
                    ),
                    ft.Divider(height=20, color=ft.Colors.WHITE10),
                    ft.Text(
                        "Ficheiro CSV esperado: Data,N1,N2,N3,N4,N5,Bonus",
                        size=11,
                        color=ft.Colors.WHITE38,
                    ),
                    ft.Text(
                        "Coloca o totoloto.csv na pasta do projecto e clica em Atualizar.",
                        size=11,
                        color=ft.Colors.WHITE38,
                    ),
                    ft.Divider(height=10, color=ft.Colors.WHITE10),
                    ft.Row([
                        ft.FilledButton(
                            "Atualizar Base de Dados",
                            icon=ft.Icons.STORAGE,
                            on_click=self.refresh_data,
                            style=ft.ButtonStyle(bgcolor=GOLD, color=NAVY),
                        ),
                        ft.OutlinedButton(
                            "Recarregar",
                            icon=ft.Icons.REFRESH,
                            on_click=self.refresh_data,
                        ),
                    ], spacing=10),
                ]),
                padding=30,
                bgcolor=NAVY_LIGHT,
                border_radius=20,
            )
        )

        self.main_content.controls.append(
            ft.Container(
                content=ft.Column([
                    ft.Text("Sobre", size=20, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Totoloto Premium Pro v{VERSION}", size=14),
                    ft.Text("5 Numeros (1-49) + 1 Numero Bonus (1-13)", size=12, color=ft.Colors.WHITE70),
                    ft.Text("Analise estatistica com gerador inteligente.", size=12, color=ft.Colors.WHITE54),
                ]),
                padding=30,
                bgcolor=NAVY_LIGHT,
                border_radius=20,
            )
        )
        self.page.update()

    def refresh_data(self, e=None):
        def do_refresh():
            self.engine.update_database()
            self.show_dashboard()
            self.page.snack_bar = ft.SnackBar(ft.Text("Base de dados atualizada!"))
            self.page.snack_bar.open = True
            self.page.update()

        self.main_content.controls.append(ft.ProgressBar(color=GOLD))
        self.page.update()
        threading.Thread(target=do_refresh, daemon=True).start()


def main(page: ft.Page):
    TotolotoApp(page)


if __name__ == "__main__":
    ft.run(main)
