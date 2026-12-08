"""BlueCoast dashboard: login, role-based navigation, analytics pages and governance page."""
import os

import streamlit as st

from lib import analytics, auth, data, governance, theme

auth.load_dotenv()
st.set_page_config(page_title="BlueCoast", page_icon="🌊", layout="wide")
try:                                    # online demo: passwords come from the Streamlit "Secrets" box
    for k, v in st.secrets.items():
        os.environ.setdefault(k, str(v))
except Exception:                       # noqa: BLE001 - no secrets file (Docker and local runs use .env)
    pass
theme.apply()

BRAND = "<div class='brand'><span>🌊</span>BlueCoast</div>"
st.session_state.setdefault("user", None)

if st.session_state.user is None:
    _, mid, _ = st.columns([1, 1.1, 1])
    with mid, theme.card("login"):
        theme.md(BRAND + "<div class='h'>Sign in</div><div class='muted'>Bathing water quality of Tunisian "
                         "beaches (simulated data, university project).</div>")
        if not auth.passwords_configured():
            st.error("No password is configured. Copy .env.example to .env and restart (see README).")
        with st.form("login", border=False):
            name = st.text_input("User")
            pwd = st.text_input("Password", type="password")
            go = st.form_submit_button("Sign in", type="primary", width="stretch")
        if go:
            user = auth.check(name, pwd)
            if user:
                st.session_state.user = user
                st.rerun()
            else:
                st.error("Wrong user or password.")
    st.stop()

user = st.session_state.user
PAGES = {"Dashboard": ":material/grid_view:", "Beach map": ":material/map:",
         "Beach explorer": ":material/beach_access:", "Trends": ":material/timeline:",
         "P90 analysis": ":material/bar_chart:", "Data and lineage": ":material/table_view:"}
if user["role"] == "governance":
    PAGES["Governance"] = ":material/admin_panel_settings:"
if st.session_state.get("page") not in PAGES:
    st.session_state.page = "Dashboard"


def sign_out():
    auth.log_access(user["name"], user["role"], "logout")
    st.session_state.clear()


with st.sidebar:
    theme.md(BRAND)
    theme.md("<div class='section'>ANALYTICS</div>")
    for name, icon in PAGES.items():
        if name == "Governance":
            theme.md("<div class='section'>GOVERNANCE</div>")
        st.button(name, icon=icon, key=f"nav_{name.replace(' ', '_')}", width="stretch",
                  type="primary" if st.session_state.page == name else "tertiary",
                  on_click=analytics.nav_to, args=(name,))

try:
    cls = data.load("classes", user)
    analytics.sidebar_priority(cls)
    st.sidebar.button("Sign out", icon=":material/logout:", on_click=sign_out, width="stretch")

    # ------------------------------------------------------------ top bar
    a, b, c = st.columns([1.5, 2, .6], vertical_alignment="center")
    a.markdown(f"<div class='user'><div class='avatar'>{user['name'][:2].upper()}</div><div><b>{user['name'].title()}"
               f"</b><br><small>{theme.esc(user['label'])}</small></div></div>", unsafe_allow_html=True)
    b.selectbox("Search a beach", sorted(cls["beach"]), index=None, placeholder="🔍  Search a beach…",
                key="search", on_change=analytics.search, label_visibility="collapsed")
    c.button("Refresh", icon=":material/refresh:", on_click=st.cache_data.clear, width="stretch",
             help="Reload the gold tables (after a new Spark run).")

    if st.session_state.page == "Governance":
        governance.render(user)       # also re-checked inside data.load: role must be governance
    else:
        analytics.render(user, st.session_state.page)
except PermissionError as e:
    st.error(f"Access denied: {e}")
except Exception as e:                # noqa: BLE001 - tell the user what is wrong instead of a stack trace
    st.error(f"Data not available: {e}. Check LAKE and that the gold tables exist (RUN.md step 6).")
