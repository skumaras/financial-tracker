"""
============================================================
  FINANCIAL MANAGEMENT TRACKER — ANDROID
  IB Computer Science Internal Assessment

  Language  : Python 3
  Framework : KivyMD 1.1+
  Database  : SQLite3  (works natively on Android)
  Build     : Buildozer  →  .apk

  Install dependencies:
      pip install kivy kivymd buildozer

  Run on desktop (for testing):
      python main.py

  Build Android APK:
      buildozer android debug
============================================================
"""

# ── Standard library ─────────────────────────────────────────
import sqlite3
import calendar
from datetime import datetime, date

# ── Kivy core ─────────────────────────────────────────────────
from kivy.lang    import Builder
from kivy.metrics import dp
from kivy.clock   import Clock

# ── KivyMD widgets ────────────────────────────────────────────
from kivymd.app                  import MDApp
from kivymd.uix.screen           import MDScreen
from kivymd.uix.card             import MDCard
from kivymd.uix.label            import MDLabel
from kivymd.uix.button           import MDRaisedButton, MDFlatButton, MDIconButton
from kivymd.uix.textfield        import MDTextField
from kivymd.uix.menu             import MDDropdownMenu
from kivymd.uix.dialog           import MDDialog
from kivymd.uix.list             import TwoLineIconListItem, IconLeftWidget, OneLineListItem
from kivymd.uix.boxlayout        import MDBoxLayout
from kivymd.uix.gridlayout       import MDGridLayout
from kivymd.uix.progressbar      import MDProgressBar
from kivymd.uix.snackbar         import Snackbar
from kivymd.uix.bottomnavigation import MDBottomNavigation, MDBottomNavigationItem
from kivymd.uix.scrollview       import MDScrollView
from kivymd.uix.divider          import MDDivider
from kivymd.uix.toolbar          import MDTopAppBar

# ── Optional matplotlib (for Reports chart) ───────────────────
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.figure import Figure
    from kivy.garden.matplotlib.backend_kivyagg import FigureCanvasKivyAgg
    MATPLOTLIB_AVAILABLE = True
except Exception:
    MATPLOTLIB_AVAILABLE = False


# =============================================================================
#  KV LAYOUT STRING
#  Defines static structure; dynamic content is built in Python
# =============================================================================

KV = """
# ── Root screen ──────────────────────────────────────────────
MDScreen:
    name: "root"

    MDBoxLayout:
        orientation: "vertical"

        # App-wide top bar
        MDTopAppBar:
            title: "💰 Financial Tracker"
            elevation: 4
            md_bg_color: app.primary

        # Bottom navigation tabs
        MDBottomNavigation:
            id: bottom_nav
            panel_color: app.surface
            text_color_active: app.primary
            selected_color_background: app.primary_light

            MDBottomNavigationItem:
                name: "dashboard"
                text: "Dashboard"
                icon: "view-dashboard"
                on_tab_press: app.on_tab("dashboard")
                DashboardTab:
                    id: dash_tab

            MDBottomNavigationItem:
                name: "transactions"
                text: "Add / View"
                icon: "swap-horizontal"
                on_tab_press: app.on_tab("transactions")
                TransactionsTab:
                    id: txn_tab

            MDBottomNavigationItem:
                name: "budget"
                text: "Budget"
                icon: "wallet-outline"
                on_tab_press: app.on_tab("budget")
                BudgetTab:
                    id: budget_tab

            MDBottomNavigationItem:
                name: "savings"
                text: "Savings"
                icon: "piggy-bank-outline"
                on_tab_press: app.on_tab("savings")
                SavingsTab:
                    id: savings_tab

            MDBottomNavigationItem:
                name: "reports"
                text: "Reports"
                icon: "chart-pie"
                on_tab_press: app.on_tab("reports")
                ReportsTab:
                    id: reports_tab
"""


# =============================================================================
#  DATABASE MANAGER
#  Identical business logic to the desktop version
# =============================================================================

class DatabaseManager:
    """Manages the SQLite database connection and all CRUD operations."""

    def __init__(self, db_name="financial_tracker.db"):
        self.connection = sqlite3.connect(db_name)
        self.connection.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        c = self.connection.cursor()

        c.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                date        TEXT    NOT NULL,
                type        TEXT    NOT NULL CHECK(type IN ('Income','Expense')),
                category    TEXT    NOT NULL,
                amount      REAL    NOT NULL CHECK(amount > 0),
                description TEXT,
                created_at  TEXT    DEFAULT CURRENT_TIMESTAMP
            )""")

        c.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                category     TEXT    NOT NULL,
                limit_amount REAL    NOT NULL CHECK(limit_amount > 0),
                month        INTEGER NOT NULL,
                year         INTEGER NOT NULL,
                UNIQUE(category, month, year)
            )""")

        c.execute("""
            CREATE TABLE IF NOT EXISTS savings_goals (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                name           TEXT    NOT NULL,
                target_amount  REAL    NOT NULL CHECK(target_amount > 0),
                current_amount REAL    DEFAULT 0,
                deadline       TEXT,
                created_date   TEXT    DEFAULT CURRENT_TIMESTAMP,
                status         TEXT    DEFAULT 'Active'
            )""")

        self.connection.commit()

    def execute(self, query, params=()):
        c = self.connection.cursor()
        c.execute(query, params)
        self.connection.commit()
        return c

    def fetchall(self, query, params=()):
        c = self.connection.cursor()
        c.execute(query, params)
        return c.fetchall()

    def fetchone(self, query, params=()):
        c = self.connection.cursor()
        c.execute(query, params)
        return c.fetchone()

    def close(self):
        if self.connection:
            self.connection.close()


# =============================================================================
#  SHARED HELPERS
# =============================================================================

EXPENSE_CATS = [
    "Food & Dining", "Transport", "Housing", "Utilities",
    "Entertainment", "Healthcare", "Education", "Shopping",
    "Personal Care", "Other"
]
INCOME_CATS = [
    "Salary / Wages", "Part-time Job", "Freelance",
    "Family Support", "Scholarship", "Other"
]

# Colour constants (RGBA)
CLR_INC  = [0.30, 0.69, 0.49, 1]   # green
CLR_EXP  = [0.97, 0.36, 0.42, 1]   # red
CLR_WARN = [0.97, 0.64, 0.36, 1]   # orange
CLR_CARD = [0.19, 0.19, 0.30, 1]
CLR_BG   = [0.12, 0.12, 0.18, 1]
CLR_MUTE = [0.60, 0.60, 0.73, 1]


def snack(msg):
    """Show a short notification bar."""
    Snackbar(
        text=msg,
        snackbar_x="8dp",
        snackbar_y="8dp",
        size_hint_x=0.95,
    ).open()


def make_card(padding=dp(12), height=None, spacing=dp(6)):
    """Return a styled MDCard."""
    card = MDCard(
        elevation=3,
        radius=[dp(12)],
        padding=padding,
        md_bg_color=CLR_CARD,
        size_hint_y=None,
    )
    if height:
        card.height = height
    else:
        card.bind(minimum_height=card.setter("height"))
    return card


def section_label(text):
    """Return a bold section-title label."""
    return MDLabel(
        text=text,
        bold=True,
        theme_text_color="Primary",
        size_hint_y=None,
        height=dp(38),
        font_size=dp(14),
    )


def muted_label(text, italic=False):
    """Return a muted secondary label."""
    lbl = MDLabel(
        text=text,
        theme_text_color="Secondary",
        size_hint_y=None,
        height=dp(30),
        font_size=dp(12),
    )
    if italic:
        lbl.italic = True
    return lbl


def dropdown_menu(caller, items_list, callback, width=dp(240)):
    """
    Build and open an MDDropdownMenu.
    items_list : list of strings to display.
    callback   : function(selected_text) called on selection.
    """
    menu_ref = [None]   # mutable container so the lambda can close over it

    items = []
    for item_text in items_list:
        items.append({
            "text": item_text,
            "viewclass": "OneLineListItem",
            "on_release": (
                lambda t=item_text: [callback(t), menu_ref[0].dismiss()]
            ),
        })

    menu_ref[0] = MDDropdownMenu(
        caller=caller,
        items=items,
        width_mult=4,
        max_height=dp(260),
    )
    menu_ref[0].open()


# =============================================================================
#  TAB 1 — DASHBOARD
# =============================================================================

class DashboardTab(MDBoxLayout):
    """
    Pay-cycle dashboard.
    Income Month (selected)  →  Expenses Month (selected + 1)
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding     = [dp(10), dp(6)]
        self.spacing     = dp(8)

        now = datetime.now()
        self._m = now.month
        self._y = now.year

        self._build_ui()

    # ── Build static skeleton ─────────────────────────────────

    def _build_ui(self):
        # Period selector row
        ctrl = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8),
        )
        self.period_btn = MDRaisedButton(
            text=self._period_text(),
            size_hint_x=0.72,
            on_release=self._open_period_menu,
        )
        today_btn = MDIconButton(
            icon="calendar-today",
            theme_icon_color="Custom",
            icon_color=[0.6, 0.6, 0.9, 1],
            on_release=self._jump_today,
        )
        ctrl.add_widget(self.period_btn)
        ctrl.add_widget(today_btn)
        self.add_widget(ctrl)

        # Summary cards — populated in refresh()
        self.cards_row = MDGridLayout(
            cols=3,
            size_hint_y=None,
            height=dp(105),
            spacing=dp(8),
        )
        self.add_widget(self.cards_row)

        # Scrollable transaction list
        scroll = MDScrollView()
        self.txn_box = MDBoxLayout(
            orientation="vertical",
            spacing=dp(4),
            size_hint_y=None,
            padding=[0, dp(4)],
        )
        self.txn_box.bind(minimum_height=self.txn_box.setter("height"))
        scroll.add_widget(self.txn_box)
        self.add_widget(scroll)

    # ── Period controls ───────────────────────────────────────

    def _period_text(self):
        return f"{calendar.month_name[self._m]}  {self._y}"

    def _jump_today(self, *a):
        now = datetime.now()
        self._m, self._y = now.month, now.year
        self.period_btn.text = self._period_text()
        self.refresh()

    def _open_period_menu(self, btn):
        now   = datetime.now()
        items = []
        for delta in range(-18, 4):
            raw_m = (now.month - 1 + delta) % 12
            m     = raw_m + 1
            y     = now.year + (now.month - 1 + delta) // 12
            items.append(f"{calendar.month_name[m]} {y}")

        def on_pick(txt):
            parts = txt.split()
            self._m = list(calendar.month_name).index(parts[0])
            self._y = int(parts[1])
            self.period_btn.text = self._period_text()
            self.refresh()

        dropdown_menu(btn, items, on_pick)

    # ── Refresh ───────────────────────────────────────────────

    def refresh(self, *a):
        db = MDApp.get_running_app().db
        m, y = self._m, self._y

        # Expense month = income month + 1
        exp_m = m % 12 + 1
        exp_y = y + (1 if m == 12 else 0)

        ym     = f"{y}-{m:02d}"
        exp_ym = f"{exp_y}-{exp_m:02d}"

        inc = db.fetchone(
            "SELECT COALESCE(SUM(amount),0) FROM transactions "
            "WHERE type='Income' AND substr(date,1,7)=?", (ym,))[0]
        exp = db.fetchone(
            "SELECT COALESCE(SUM(amount),0) FROM transactions "
            "WHERE type='Expense' AND substr(date,1,7)=?", (exp_ym,))[0]
        bal = inc - exp

        # ── Rebuild summary cards ─────────────────────────────
        self.cards_row.clear_widgets()
        inc_lbl = calendar.month_abbr[m]
        exp_lbl = calendar.month_abbr[exp_m]
        bal_clr = CLR_INC if bal >= 0 else CLR_EXP

        for label, value, color in [
            (f"Income\n{inc_lbl} {y}",      f"${inc:,.0f}",  CLR_INC),
            (f"Expenses\n{exp_lbl} {exp_y}", f"${exp:,.0f}",  CLR_EXP),
            ("Net Balance",                  f"${bal:,.0f}",  bal_clr),
        ]:
            card = make_card(padding=dp(8), height=dp(105))
            inner = MDBoxLayout(orientation="vertical", spacing=dp(2))
            inner.add_widget(MDLabel(
                text=label, font_size=dp(10.5),
                theme_text_color="Secondary",
                halign="center", valign="middle",
                size_hint_y=0.42))
            inner.add_widget(MDLabel(
                text=value, bold=True,
                theme_text_color="Custom",
                text_color=color,
                halign="center", valign="middle",
                font_size=dp(15), size_hint_y=0.58))
            card.add_widget(inner)
            self.cards_row.add_widget(card)

        # ── Rebuild transaction sections ──────────────────────
        self.txn_box.clear_widgets()

        sections = [
            (f"💵  Income — {calendar.month_name[m]} {y}",
             "SELECT * FROM transactions WHERE type='Income' "
             "AND substr(date,1,7)=? ORDER BY date DESC", (ym,)),
            (f"💸  Expenses — {calendar.month_name[exp_m]} {exp_y}",
             "SELECT * FROM transactions WHERE type='Expense' "
             "AND substr(date,1,7)=? ORDER BY date DESC", (exp_ym,)),
        ]

        for title, query, params in sections:
            self.txn_box.add_widget(section_label(title))
            rows = db.fetchall(query, params)
            if rows:
                for row in rows:
                    self.txn_box.add_widget(_txn_list_item(row))
            else:
                self.txn_box.add_widget(muted_label("  No records found.", italic=True))
            self.txn_box.add_widget(MDDivider(size_hint_y=None, height=dp(1)))


# =============================================================================
#  TAB 2 — TRANSACTIONS
# =============================================================================

class TransactionsTab(MDBoxLayout):
    """Add new transactions and view/delete existing ones."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding     = [dp(10), dp(6)]
        self.spacing     = dp(6)

        # State for dropdowns
        self._txn_type = "Expense"
        self._txn_cat  = EXPENSE_CATS[0]
        self._dialog   = None

        self._build_ui()

    def _build_ui(self):
        scroll = MDScrollView()
        inner  = MDBoxLayout(
            orientation="vertical",
            spacing=dp(10),
            size_hint_y=None,
            padding=[0, dp(4)],
        )
        inner.bind(minimum_height=inner.setter("height"))

        # ── Add Transaction form card ─────────────────────────
        form_card = make_card(padding=dp(14))
        form_inner = MDBoxLayout(orientation="vertical", spacing=dp(8),
                                  size_hint_y=None)
        form_inner.bind(minimum_height=form_inner.setter("height"))

        form_inner.add_widget(section_label("➕  Add Transaction"))

        # Type selector
        self.type_btn = MDRaisedButton(
            text=f"Type: {self._txn_type}",
            size_hint_x=1,
            on_release=self._open_type_menu,
        )
        form_inner.add_widget(self.type_btn)

        # Category selector
        self.cat_btn = MDRaisedButton(
            text=f"Category: {self._txn_cat}",
            size_hint_x=1,
            on_release=self._open_cat_menu,
        )
        form_inner.add_widget(self.cat_btn)

        # Amount field
        self.amt_field = MDTextField(
            hint_text="Amount ($)",
            input_filter="float",
            size_hint_y=None,
            height=dp(56),
        )
        form_inner.add_widget(self.amt_field)

        # Date field
        self.date_field = MDTextField(
            hint_text="Date (YYYY-MM-DD)",
            text=date.today().strftime("%Y-%m-%d"),
            size_hint_y=None,
            height=dp(56),
        )
        form_inner.add_widget(self.date_field)

        # Description field
        self.desc_field = MDTextField(
            hint_text="Description (optional)",
            size_hint_y=None,
            height=dp(56),
        )
        form_inner.add_widget(self.desc_field)

        # Submit button
        form_inner.add_widget(MDRaisedButton(
            text="💾  Save Transaction",
            size_hint_x=1,
            on_release=self._add_transaction,
        ))

        form_card.add_widget(form_inner)
        inner.add_widget(form_card)

        # ── Transaction list ──────────────────────────────────
        inner.add_widget(section_label("📋  All Transactions"))

        self.list_box = MDBoxLayout(
            orientation="vertical",
            spacing=dp(2),
            size_hint_y=None,
        )
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        inner.add_widget(self.list_box)

        scroll.add_widget(inner)
        self.add_widget(scroll)

    # ── Dropdown helpers ──────────────────────────────────────

    def _open_type_menu(self, btn):
        def pick(t):
            self._txn_type = t
            self.type_btn.text = f"Type: {t}"
            self._txn_cat = (INCOME_CATS if t == "Income" else EXPENSE_CATS)[0]
            self.cat_btn.text = f"Category: {self._txn_cat}"
        dropdown_menu(btn, ["Income", "Expense"], pick)

    def _open_cat_menu(self, btn):
        cats = INCOME_CATS if self._txn_type == "Income" else EXPENSE_CATS
        def pick(c):
            self._txn_cat = c
            self.cat_btn.text = f"Category: {c}"
        dropdown_menu(btn, cats, pick)

    # ── Add transaction ───────────────────────────────────────

    def _add_transaction(self, *a):
        db = MDApp.get_running_app().db

        # Validate amount
        try:
            amount = float(self.amt_field.text)
            if amount <= 0:
                raise ValueError
        except (ValueError, TypeError):
            snack("⚠️  Enter a valid positive amount.")
            return

        # Validate date
        txn_date = self.date_field.text.strip()
        try:
            datetime.strptime(txn_date, "%Y-%m-%d")
        except ValueError:
            snack("⚠️  Date must be YYYY-MM-DD (e.g. 2025-03-01).")
            return

        desc = self.desc_field.text.strip()

        db.execute(
            "INSERT INTO transactions (date, type, category, amount, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (txn_date, self._txn_type, self._txn_cat, amount, desc),
        )

        # Budget alert check for expenses
        if self._txn_type == "Expense":
            self._check_budget(self._txn_cat, txn_date)

        # Clear fields
        self.amt_field.text  = ""
        self.desc_field.text = ""
        self.date_field.text = date.today().strftime("%Y-%m-%d")

        self.refresh()
        MDApp.get_running_app().refresh_all_except("transactions")
        snack("✅  Transaction saved!")

    def _check_budget(self, category, txn_date):
        db    = MDApp.get_running_app().db
        month = int(txn_date[5:7])
        year  = int(txn_date[:4])
        ym    = f"{year}-{month:02d}"

        budget = db.fetchone(
            "SELECT limit_amount FROM budgets "
            "WHERE category=? AND month=? AND year=?",
            (category, month, year))
        if not budget:
            return

        spent = db.fetchone(
            "SELECT COALESCE(SUM(amount),0) FROM transactions "
            "WHERE type='Expense' AND category=? AND substr(date,1,7)=?",
            (category, ym))[0]

        pct = (spent / budget["limit_amount"]) * 100
        if pct >= 100:
            snack(f"🚨  Budget EXCEEDED for {category}! ({pct:.0f}%)")
        elif pct >= 80:
            snack(f"⚠️  Budget warning for {category} — {pct:.0f}% used.")

    def _confirm_delete(self, txn_id, item_widget):
        """Show confirmation dialog before deleting a transaction."""
        dialog = MDDialog(
            title="Delete Transaction?",
            text="This cannot be undone.",
            buttons=[
                MDFlatButton(
                    text="CANCEL",
                    on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="DELETE",
                    md_bg_color=CLR_EXP,
                    on_release=lambda x: self._do_delete(txn_id, dialog)),
            ],
        )
        dialog.open()

    def _do_delete(self, txn_id, dialog):
        db = MDApp.get_running_app().db
        db.execute("DELETE FROM transactions WHERE id=?", (txn_id,))
        dialog.dismiss()
        self.refresh()
        MDApp.get_running_app().refresh_all_except("transactions")
        snack("🗑️  Transaction deleted.")

    # ── Refresh ───────────────────────────────────────────────

    def refresh(self, *a):
        db = MDApp.get_running_app().db
        self.list_box.clear_widgets()

        rows = db.fetchall(
            "SELECT * FROM transactions ORDER BY date DESC, id DESC")

        if not rows:
            self.list_box.add_widget(muted_label(
                "No transactions yet. Add one above.", italic=True))
            return

        for row in rows:
            item = _txn_list_item(row)
            # Long-press / secondary action → delete button
            del_btn = MDIconButton(
                icon="delete-outline",
                theme_icon_color="Custom",
                icon_color=CLR_EXP,
                pos_hint={"center_y": 0.5},
            )
            txn_id = row["id"]
            del_btn.bind(on_release=lambda x, tid=txn_id, w=item:
                         self._confirm_delete(tid, w))
            item.add_widget(del_btn)
            self.list_box.add_widget(item)


# =============================================================================
#  TAB 3 — BUDGET
# =============================================================================

class BudgetTab(MDBoxLayout):
    """Set monthly budget limits and view spending progress."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding     = [dp(10), dp(6)]
        self.spacing     = dp(6)

        self._budget_cat  = EXPENSE_CATS[0]
        self._budget_month = datetime.now().month
        self._budget_year  = datetime.now().year

        self._build_ui()

    def _build_ui(self):
        scroll = MDScrollView()
        inner  = MDBoxLayout(
            orientation="vertical", spacing=dp(10),
            size_hint_y=None, padding=[0, dp(4)])
        inner.bind(minimum_height=inner.setter("height"))

        # ── Set budget form ───────────────────────────────────
        form_card  = make_card(padding=dp(14))
        form_inner = MDBoxLayout(orientation="vertical", spacing=dp(8),
                                  size_hint_y=None)
        form_inner.bind(minimum_height=form_inner.setter("height"))
        form_inner.add_widget(section_label("📋  Set Budget Limit"))

        self.bcat_btn = MDRaisedButton(
            text=f"Category: {self._budget_cat}",
            size_hint_x=1,
            on_release=self._open_cat_menu,
        )
        form_inner.add_widget(self.bcat_btn)

        self.blimit_field = MDTextField(
            hint_text="Monthly Limit ($)",
            input_filter="float",
            size_hint_y=None,
            height=dp(56),
        )
        form_inner.add_widget(self.blimit_field)

        # Month picker
        self.bmonth_btn = MDRaisedButton(
            text=f"Month: {calendar.month_abbr[self._budget_month]}",
            size_hint_x=1,
            on_release=self._open_month_menu,
        )
        form_inner.add_widget(self.bmonth_btn)

        # Year picker
        self.byear_btn = MDRaisedButton(
            text=f"Year: {self._budget_year}",
            size_hint_x=1,
            on_release=self._open_year_menu,
        )
        form_inner.add_widget(self.byear_btn)

        form_inner.add_widget(MDRaisedButton(
            text="💾  Save Budget",
            size_hint_x=1,
            on_release=self._save_budget,
        ))
        form_card.add_widget(form_inner)
        inner.add_widget(form_card)

        # ── Budget progress list ──────────────────────────────
        inner.add_widget(section_label("📊  Budget Overview"))
        self.progress_box = MDBoxLayout(
            orientation="vertical", spacing=dp(6),
            size_hint_y=None)
        self.progress_box.bind(minimum_height=self.progress_box.setter("height"))
        inner.add_widget(self.progress_box)

        scroll.add_widget(inner)
        self.add_widget(scroll)

    # ── Dropdown helpers ──────────────────────────────────────

    def _open_cat_menu(self, btn):
        def pick(c):
            self._budget_cat = c
            self.bcat_btn.text = f"Category: {c}"
        dropdown_menu(btn, EXPENSE_CATS, pick)

    def _open_month_menu(self, btn):
        months = [calendar.month_name[i] for i in range(1, 13)]
        def pick(m):
            self._budget_month = list(calendar.month_name).index(m)
            self.bmonth_btn.text = f"Month: {calendar.month_abbr[self._budget_month]}"
        dropdown_menu(btn, months, pick)

    def _open_year_menu(self, btn):
        years = [str(y) for y in range(2020, 2032)]
        def pick(y):
            self._budget_year = int(y)
            self.byear_btn.text = f"Year: {y}"
        dropdown_menu(btn, years, pick)

    # ── Save / refresh ────────────────────────────────────────

    def _save_budget(self, *a):
        db = MDApp.get_running_app().db
        try:
            limit = float(self.blimit_field.text)
            if limit <= 0:
                raise ValueError
        except (ValueError, TypeError):
            snack("⚠️  Enter a valid positive amount.")
            return

        db.execute("""
            INSERT INTO budgets (category, limit_amount, month, year)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(category, month, year)
            DO UPDATE SET limit_amount = excluded.limit_amount
        """, (self._budget_cat, limit, self._budget_month, self._budget_year))

        self.blimit_field.text = ""
        self.refresh()
        snack(f"✅  Budget saved for {self._budget_cat}.")

    def refresh(self, *a):
        db = MDApp.get_running_app().db
        self.progress_box.clear_widgets()

        budgets = db.fetchall(
            "SELECT * FROM budgets ORDER BY year DESC, month DESC, category")

        if not budgets:
            self.progress_box.add_widget(muted_label(
                "No budgets set yet.", italic=True))
            return

        for b in budgets:
            ym = f"{b['year']}-{b['month']:02d}"
            spent = db.fetchone(
                "SELECT COALESCE(SUM(amount),0) FROM transactions "
                "WHERE type='Expense' AND category=? AND substr(date,1,7)=?",
                (b["category"], ym))[0]

            pct = min((spent / b["limit_amount"]) * 100, 100) if b["limit_amount"] else 0

            card = make_card(padding=dp(12))
            box  = MDBoxLayout(orientation="vertical", spacing=dp(6),
                               size_hint_y=None)
            box.bind(minimum_height=box.setter("height"))

            # Header row
            hrow = MDBoxLayout(
                orientation="horizontal",
                size_hint_y=None, height=dp(24))
            month_lbl = f"{calendar.month_abbr[b['month']]} {b['year']}"

            if pct >= 100:
                icon, color = "🚨", CLR_EXP
            elif pct >= 80:
                icon, color = "⚠️", CLR_WARN
            else:
                icon, color = "✅", CLR_INC

            hrow.add_widget(MDLabel(
                text=f"{icon}  {b['category']}  ({month_lbl})",
                bold=True, font_size=dp(12),
                theme_text_color="Primary",
                size_hint_x=0.7))
            hrow.add_widget(MDLabel(
                text=f"${spent:.0f} / ${b['limit_amount']:.0f}",
                font_size=dp(11),
                theme_text_color="Secondary",
                halign="right", size_hint_x=0.3))
            box.add_widget(hrow)

            # Progress bar
            bar = MDProgressBar(
                value=pct, max=100,
                size_hint_y=None, height=dp(10),
                color=CLR_EXP if pct >= 80 else CLR_INC)
            box.add_widget(bar)

            # Percentage label
            pct_row = MDBoxLayout(
                size_hint_y=None, height=dp(20),
                orientation="horizontal")
            pct_row.add_widget(MDLabel(
                text=f"{pct:.1f}% used",
                font_size=dp(10),
                theme_text_color="Secondary"))

            # Delete button
            del_btn = MDFlatButton(
                text="Remove",
                theme_text_color="Custom",
                text_color=CLR_EXP,
                size_hint_x=None, width=dp(80))
            bid = b["id"]
            del_btn.bind(on_release=lambda x, i=bid: self._delete_budget(i))
            pct_row.add_widget(del_btn)
            box.add_widget(pct_row)

            card.add_widget(box)
            self.progress_box.add_widget(card)

    def _delete_budget(self, budget_id):
        db = MDApp.get_running_app().db
        db.execute("DELETE FROM budgets WHERE id=?", (budget_id,))
        self.refresh()
        snack("🗑️  Budget removed.")


# =============================================================================
#  TAB 4 — SAVINGS GOALS
# =============================================================================

class SavingsTab(MDBoxLayout):
    """Create savings goals and track progress."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding     = [dp(10), dp(6)]
        self.spacing     = dp(6)
        self._build_ui()

    def _build_ui(self):
        scroll = MDScrollView()
        inner  = MDBoxLayout(
            orientation="vertical", spacing=dp(10),
            size_hint_y=None, padding=[0, dp(4)])
        inner.bind(minimum_height=inner.setter("height"))

        # ── Add goal form ─────────────────────────────────────
        form_card  = make_card(padding=dp(14))
        form_inner = MDBoxLayout(orientation="vertical", spacing=dp(8),
                                  size_hint_y=None)
        form_inner.bind(minimum_height=form_inner.setter("height"))
        form_inner.add_widget(section_label("🎯  New Savings Goal"))

        self.gname_field = MDTextField(
            hint_text="Goal Name (e.g. New Laptop)",
            size_hint_y=None, height=dp(56))
        form_inner.add_widget(self.gname_field)

        self.gtarget_field = MDTextField(
            hint_text="Target Amount ($)",
            input_filter="float",
            size_hint_y=None, height=dp(56))
        form_inner.add_widget(self.gtarget_field)

        self.gdeadline_field = MDTextField(
            hint_text="Deadline (YYYY-MM-DD, optional)",
            size_hint_y=None, height=dp(56))
        form_inner.add_widget(self.gdeadline_field)

        form_inner.add_widget(MDRaisedButton(
            text="🎯  Add Goal",
            size_hint_x=1,
            on_release=self._add_goal,
        ))
        form_card.add_widget(form_inner)
        inner.add_widget(form_card)

        # ── Goals list ────────────────────────────────────────
        inner.add_widget(section_label("🏦  Your Goals"))
        self.goals_box = MDBoxLayout(
            orientation="vertical", spacing=dp(8),
            size_hint_y=None)
        self.goals_box.bind(minimum_height=self.goals_box.setter("height"))
        inner.add_widget(self.goals_box)

        scroll.add_widget(inner)
        self.add_widget(scroll)

    # ── Actions ───────────────────────────────────────────────

    def _add_goal(self, *a):
        db   = MDApp.get_running_app().db
        name = self.gname_field.text.strip()
        dl   = self.gdeadline_field.text.strip() or None

        if not name:
            snack("⚠️  Enter a goal name.")
            return
        try:
            target = float(self.gtarget_field.text)
            if target <= 0:
                raise ValueError
        except (ValueError, TypeError):
            snack("⚠️  Enter a valid target amount.")
            return
        if dl:
            try:
                datetime.strptime(dl, "%Y-%m-%d")
            except ValueError:
                snack("⚠️  Deadline must be YYYY-MM-DD.")
                return

        db.execute(
            "INSERT INTO savings_goals (name, target_amount, deadline) "
            "VALUES (?, ?, ?)", (name, target, dl))

        self.gname_field.text     = ""
        self.gtarget_field.text   = ""
        self.gdeadline_field.text = ""
        self.refresh()
        snack(f"✅  Goal '{name}' created!")

    def _open_add_savings_dialog(self, goal_id, goal_name):
        """Dialog to add money toward an existing goal."""
        amt_field = MDTextField(
            hint_text="Amount to Add ($)",
            input_filter="float",
            size_hint_y=None, height=dp(56))

        dialog = MDDialog(
            title=f"Save toward: {goal_name}",
            type="custom",
            content_cls=amt_field,
            buttons=[
                MDFlatButton(
                    text="CANCEL",
                    on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="ADD",
                    on_release=lambda x: self._do_add_savings(
                        goal_id, amt_field.text, dialog)),
            ],
        )
        dialog.open()

    def _do_add_savings(self, goal_id, amt_text, dialog):
        db = MDApp.get_running_app().db
        try:
            amount = float(amt_text)
            if amount <= 0:
                raise ValueError
        except (ValueError, TypeError):
            snack("⚠️  Invalid amount.")
            return

        goal = db.fetchone(
            "SELECT * FROM savings_goals WHERE id=?", (goal_id,))
        new_amount = min(goal["current_amount"] + amount, goal["target_amount"])
        status = "Completed" if new_amount >= goal["target_amount"] else "Active"

        db.execute(
            "UPDATE savings_goals SET current_amount=?, status=? WHERE id=?",
            (new_amount, status, goal_id))

        dialog.dismiss()
        self.refresh()

        if status == "Completed":
            snack(f"🎉  Goal '{goal['name']}' fully funded!")
        else:
            snack(f"✅  ${amount:.2f} added to goal.")

    def _delete_goal(self, goal_id):
        db = MDApp.get_running_app().db
        db.execute("DELETE FROM savings_goals WHERE id=?", (goal_id,))
        self.refresh()
        snack("🗑️  Goal deleted.")

    # ── Refresh ───────────────────────────────────────────────

    def refresh(self, *a):
        db = MDApp.get_running_app().db
        self.goals_box.clear_widgets()

        goals = db.fetchall(
            "SELECT * FROM savings_goals ORDER BY status, created_date DESC")

        if not goals:
            self.goals_box.add_widget(muted_label(
                "No goals yet. Create one above!", italic=True))
            return

        for g in goals:
            pct = min(
                (g["current_amount"] / g["target_amount"]) * 100, 100
            ) if g["target_amount"] else 0

            is_done = g["status"] == "Completed"
            icon    = "✅" if is_done else "🎯"
            bar_clr = CLR_INC if is_done else [0.48, 0.42, 0.97, 1]

            card = make_card(padding=dp(14))
            box  = MDBoxLayout(orientation="vertical", spacing=dp(8),
                               size_hint_y=None)
            box.bind(minimum_height=box.setter("height"))

            # Header
            hrow = MDBoxLayout(
                orientation="horizontal",
                size_hint_y=None, height=dp(28))
            hrow.add_widget(MDLabel(
                text=f"{icon}  {g['name']}",
                bold=True, font_size=dp(13),
                theme_text_color="Primary",
                size_hint_x=0.65))
            hrow.add_widget(MDLabel(
                text=f"${g['current_amount']:.0f} / ${g['target_amount']:.0f}",
                font_size=dp(11),
                theme_text_color="Secondary",
                halign="right", size_hint_x=0.35))
            box.add_widget(hrow)

            # Progress bar
            box.add_widget(MDProgressBar(
                value=pct, max=100,
                size_hint_y=None, height=dp(10),
                color=bar_clr))

            # Meta row
            meta = MDBoxLayout(
                orientation="horizontal",
                size_hint_y=None, height=dp(24))
            deadline_txt = f"Deadline: {g['deadline']}" if g["deadline"] else ""
            meta.add_widget(MDLabel(
                text=f"{pct:.1f}%  {deadline_txt}",
                font_size=dp(10),
                theme_text_color="Secondary",
                size_hint_x=0.55))

            if not is_done:
                add_btn = MDFlatButton(
                    text="+ Add Savings",
                    size_hint_x=None, width=dp(120))
                gid = g["id"]
                gname = g["name"]
                add_btn.bind(on_release=lambda x, i=gid, n=gname:
                             self._open_add_savings_dialog(i, n))
                meta.add_widget(add_btn)

            del_btn = MDFlatButton(
                text="Delete",
                theme_text_color="Custom",
                text_color=CLR_EXP,
                size_hint_x=None, width=dp(70))
            gid = g["id"]
            del_btn.bind(on_release=lambda x, i=gid: self._delete_goal(i))
            meta.add_widget(del_btn)
            box.add_widget(meta)

            card.add_widget(box)
            self.goals_box.add_widget(card)


# =============================================================================
#  TAB 5 — REPORTS
# =============================================================================

class ReportsTab(MDBoxLayout):
    """Monthly spending charts and summary statistics."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding     = [dp(10), dp(6)]
        self.spacing     = dp(8)

        now = datetime.now()
        self._m = now.month
        self._y = now.year

        self._build_ui()

    def _build_ui(self):
        # Period selector row
        ctrl = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None, height=dp(48), spacing=dp(8))

        self.rmonth_btn = MDRaisedButton(
            text=f"Month: {calendar.month_abbr[self._m]}",
            size_hint_x=0.45,
            on_release=self._open_month_menu)
        self.ryear_btn = MDRaisedButton(
            text=f"Year: {self._y}",
            size_hint_x=0.3,
            on_release=self._open_year_menu)
        gen_btn = MDRaisedButton(
            text="📈 Go",
            size_hint_x=0.25,
            on_release=lambda x: self.refresh())

        ctrl.add_widget(self.rmonth_btn)
        ctrl.add_widget(self.ryear_btn)
        ctrl.add_widget(gen_btn)
        self.add_widget(ctrl)

        # Stats summary card
        self.stats_card = make_card(padding=dp(14))
        self.stats_box  = MDBoxLayout(
            orientation="vertical", spacing=dp(6),
            size_hint_y=None)
        self.stats_box.bind(minimum_height=self.stats_box.setter("height"))
        self.stats_card.add_widget(self.stats_box)
        self.add_widget(self.stats_card)

        # Chart area
        self.chart_area = MDBoxLayout(
            orientation="vertical", size_hint_y=1)
        self.add_widget(self.chart_area)

    def _open_month_menu(self, btn):
        months = [calendar.month_name[i] for i in range(1, 13)]
        def pick(m):
            self._m = list(calendar.month_name).index(m)
            self.rmonth_btn.text = f"Month: {calendar.month_abbr[self._m]}"
        dropdown_menu(btn, months, pick)

    def _open_year_menu(self, btn):
        years = [str(y) for y in range(2020, 2032)]
        def pick(y):
            self._y = int(y)
            self.ryear_btn.text = f"Year: {y}"
        dropdown_menu(btn, years, pick)

    def refresh(self, *a):
        db  = MDApp.get_running_app().db
        m, y = self._m, self._y
        ym   = f"{y}-{m:02d}"

        # Fetch data
        total_inc = db.fetchone(
            "SELECT COALESCE(SUM(amount),0) FROM transactions "
            "WHERE type='Income' AND substr(date,1,7)=?", (ym,))[0]
        total_exp = db.fetchone(
            "SELECT COALESCE(SUM(amount),0) FROM transactions "
            "WHERE type='Expense' AND substr(date,1,7)=?", (ym,))[0]
        bal = total_inc - total_exp

        exp_by_cat = db.fetchall("""
            SELECT category, SUM(amount) AS total
            FROM transactions
            WHERE type='Expense' AND substr(date,1,7)=?
            GROUP BY category ORDER BY total DESC
        """, (ym,))

        # ── Summary stats ─────────────────────────────────────
        self.stats_box.clear_widgets()
        self.stats_box.add_widget(section_label(
            f"📊  {calendar.month_name[m]} {y}"))

        for label, value, color in [
            ("Total Income",   f"${total_inc:,.2f}", CLR_INC),
            ("Total Expenses", f"${total_exp:,.2f}", CLR_EXP),
            ("Net Savings",    f"${bal:,.2f}",
             CLR_INC if bal >= 0 else CLR_EXP),
        ]:
            row = MDBoxLayout(
                orientation="horizontal",
                size_hint_y=None, height=dp(28))
            row.add_widget(MDLabel(
                text=label, font_size=dp(12),
                theme_text_color="Secondary",
                size_hint_x=0.55))
            row.add_widget(MDLabel(
                text=value, bold=True, font_size=dp(13),
                theme_text_color="Custom",
                text_color=color,
                halign="right", size_hint_x=0.45))
            self.stats_box.add_widget(row)

        # ── Expense breakdown bars ────────────────────────────
        self.stats_box.add_widget(MDDivider(size_hint_y=None, height=dp(1)))
        self.stats_box.add_widget(
            muted_label("Expense Breakdown:"))

        if exp_by_cat:
            for cat_row in exp_by_cat:
                pct = (cat_row["total"] / total_exp * 100) if total_exp else 0

                brow = MDBoxLayout(
                    orientation="horizontal",
                    size_hint_y=None, height=dp(22))
                brow.add_widget(MDLabel(
                    text=cat_row["category"],
                    font_size=dp(11),
                    theme_text_color="Secondary",
                    size_hint_x=0.42))
                brow.add_widget(MDLabel(
                    text=f"${cat_row['total']:.0f}  ({pct:.0f}%)",
                    font_size=dp(11),
                    theme_text_color="Primary",
                    halign="right",
                    size_hint_x=0.28))
                self.stats_box.add_widget(brow)

                self.stats_box.add_widget(MDProgressBar(
                    value=pct, max=100,
                    size_hint_y=None, height=dp(7),
                    color=[0.48, 0.42, 0.97, 1]))
        else:
            self.stats_box.add_widget(muted_label(
                "No expenses recorded this month.", italic=True))

        # ── Matplotlib pie chart (if available) ──────────────
        self.chart_area.clear_widgets()
        if MATPLOTLIB_AVAILABLE and exp_by_cat:
            self._draw_pie(exp_by_cat)
        elif not MATPLOTLIB_AVAILABLE:
            self.chart_area.add_widget(muted_label(
                "Install kivy.garden.matplotlib for charts.", italic=True))

    def _draw_pie(self, exp_by_cat):
        labels = [r["category"] for r in exp_by_cat]
        values = [r["total"]    for r in exp_by_cat]
        colors = ["#7C6AF7", "#F75C6A", "#4CAF7D", "#F7A25C",
                  "#5BC4F7", "#F75CB8", "#A25CF7", "#F7D75C"][:len(labels)]

        fig, ax = plt.subplots(figsize=(4, 3),
                               facecolor="#1E1E2E")
        ax.set_facecolor("#1E1E2E")
        wedges, texts, pcts = ax.pie(
            values, labels=labels, autopct="%1.1f%%",
            colors=colors, startangle=90,
            textprops={"color": "#E8E8F0", "fontsize": 7})
        for p in pcts:
            p.set_color("white")
        ax.set_title("Expenses by Category",
                     color="#E8E8F0", fontsize=9)
        fig.tight_layout()

        canvas = FigureCanvasKivyAgg(fig)
        self.chart_area.add_widget(canvas)
        plt.close(fig)


# =============================================================================
#  UTILITY — Transaction list item builder
# =============================================================================

def _txn_list_item(row):
    """Build a TwoLineIconListItem for a transaction row."""
    sign   = "+"  if row["type"] == "Income" else "−"
    color  = "#4CAF7D" if row["type"] == "Income" else "#F75C6A"
    desc   = row["description"] or row["category"]
    icon   = "arrow-up-circle" if row["type"] == "Income" else "arrow-down-circle"

    item = TwoLineIconListItem(
        text=(f"[color={color}]{sign}${row['amount']:,.2f}[/color]"
              f"   {row['category']}"),
        secondary_text=f"{row['date']}  |  {desc}",
        markup=True,
    )
    ico_widget = IconLeftWidget(
        icon=icon,
        theme_icon_color="Custom",
        icon_color=CLR_INC if row["type"] == "Income" else CLR_EXP,
    )
    item.add_widget(ico_widget)
    return item


# =============================================================================
#  MAIN APP CLASS
# =============================================================================

class FinancialApp(MDApp):
    """
    Root application class.
    Sets theme, initialises DB, and coordinates tab refreshes.
    """

    # ── Colours exposed to KV ─────────────────────────────────
    primary       = [0.49, 0.42, 0.97, 1]   # purple
    primary_light = [0.49, 0.42, 0.97, 0.15]
    surface       = [0.16, 0.16, 0.24, 1]

    def build(self):
        # Dark purple theme
        self.theme_cls.theme_style   = "Dark"
        self.theme_cls.primary_palette = "DeepPurple"

        # Initialise database
        self.db = DatabaseManager()

        # Load KV string
        return Builder.load_string(KV)

    def on_start(self):
        """Load initial data after UI is fully built."""
        Clock.schedule_once(self._initial_refresh, 0.3)

    def _initial_refresh(self, *a):
        root = self.root
        root.ids.dash_tab.refresh()
        root.ids.txn_tab.refresh()
        root.ids.budget_tab.refresh()
        root.ids.savings_tab.refresh()
        root.ids.reports_tab.refresh()

    def on_tab(self, tab_name):
        """Called when user taps a bottom nav icon — refresh that tab."""
        tab_map = {
            "dashboard":   "dash_tab",
            "transactions":"txn_tab",
            "budget":      "budget_tab",
            "savings":     "savings_tab",
            "reports":     "reports_tab",
        }
        key = tab_map.get(tab_name)
        if key:
            Clock.schedule_once(
                lambda dt: getattr(self.root.ids, key).refresh(), 0.05)

    def refresh_all_except(self, skip):
        """
        After adding/deleting a transaction, refresh every tab
        except the one that triggered the change (it already refreshed).
        """
        tabs = {
            "dashboard":    "dash_tab",
            "transactions": "txn_tab",
            "budget":       "budget_tab",
            "savings":      "savings_tab",
            "reports":      "reports_tab",
        }
        for name, key in tabs.items():
            if name != skip:
                getattr(self.root.ids, key).refresh()

    def on_stop(self):
        """Cleanly close database on exit."""
        self.db.close()


# =============================================================================
#  ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    FinancialApp().run()
