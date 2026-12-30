"""The "Dark mode" switch in the sidebar.

Streamlit has no Python command that changes the theme. So the switch presses Light or Dark in Streamlit's own menu (top right).
That changes the whole site at once, only for this visitor, and keeps the filters. If the menu cannot be found, the switch saves
the choice in the browser, where Streamlit looks for it, and reloads the page. The two themes are in .streamlit/config.toml."""
import streamlit as st

HTML = '<button type="button" role="switch" aria-checked="false"><span class="track"><span class="dot"></span></span>Dark mode</button>'

CSS = """
button {display: inline-flex; align-items: center; gap: .6rem; padding: .35rem .2rem; border: 0; border-radius: 6px; background: none; color: var(--st-text-color); font: inherit; font-size: .95rem; cursor: pointer;}
button:focus-visible {outline: 2px solid var(--st-primary-color); outline-offset: 2px;}
.track {width: 2.2rem; height: 1.25rem; border-radius: 1rem; background: #7d8794; position: relative; transition: background .15s;}
.dot {position: absolute; top: .15rem; left: .15rem; width: .95rem; height: .95rem; border-radius: 50%; background: #fff; transition: transform .15s;}
[aria-checked="true"] .track {background: var(--st-primary-color);}
[aria-checked="true"] .dot {transform: translateX(.95rem);}
"""

JS = """
const find = id => document.querySelector(`[data-testid="${id}"]`);
const wait = ms => new Promise(done => setTimeout(done, ms));

function isDark() {
  const [r, g, b] = getComputedStyle(find("stApp")).backgroundColor.match(/[\\d.]+/g).map(Number);
  return r + g + b < 384;
}

// Streamlit remembers the theme separately for each page address, so save the choice for all of them.
function remember(theme, pages) {
  const base = location.pathname.replace(/[^/]*$/, "");
  try { for (const page of pages) localStorage.setItem(`stActiveTheme-${base}${page}-v2`, JSON.stringify(theme)); } catch (e) {}
}

async function pressInMenu(theme) {
  const menu = find("stMainMenuButton") || find("stMainMenu")?.querySelector("button");
  if (!menu) return false;
  const hide = document.head.appendChild(document.createElement("style"));
  hide.textContent = '[data-testid="stMainMenuPopover"] {opacity: 0 !important;}';
  try {
    if (!find("stThemeSwitcher")) menu.click();
    for (let i = 0; i < 40 && !find("stThemeSwitcher"); i++) await wait(25);
    const option = [...(find("stThemeSwitcher")?.querySelectorAll('[role="menuitemradio"]') || [])].find(o => o.textContent.trim().endsWith(theme));
    option?.click();
    if (find("stThemeSwitcher")) menu.click();
    for (let i = 0; i < 40 && find("stThemeSwitcher"); i++) await wait(25);
    return Boolean(option);
  } finally { hide.remove(); }
}

export default function ({ data, parentElement }) {
  const button = parentElement.querySelector("button");
  const show = () => button.setAttribute("aria-checked", String(isDark()));
  button.onclick = async () => {
    const theme = isDark() ? "Light" : "Dark";
    remember(theme, data.pages);
    if (!(await pressInMenu(theme))) location.reload();
    show();
    button.focus();
  };
  show();
  const watch = new MutationObserver(show);            // also follow changes made in Streamlit's menu
  watch.observe(find("stApp"), { attributes: true, attributeFilter: ["class"] });
  return () => watch.disconnect();
}
"""

_switch = st.components.v2.component("dark_mode_switch", html=HTML, css=CSS, js=JS)


def switch(pages):
    """pages: the address of every page, for example 'results'. The home page is ''."""
    with st.sidebar:
        _switch(key="dark_mode", data={"pages": pages})
