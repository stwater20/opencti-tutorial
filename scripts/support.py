"""Support actions shared by the handbook and the standalone game."""


def support_links(lang):
    if lang == "en":
        invitation = "Enjoying the series? Star it on GitHub to help others find this handbook."
        star, coffee = "View on GitHub", "Donate"
        star_label, coffee_label = "View on GitHub (opens a new tab)", "Donate (opens a new tab)"
    else:
        invitation = "喜歡這個系列嗎？歡迎到 GitHub 點一下星星，讓更多人找到這份手冊。"
        star, coffee = "前往 GitHub", "小額贊助"
        star_label, coffee_label = "前往 GitHub（另開分頁）", "小額贊助（另開分頁）"
    return f"""<div class="st-support">
      <p>{invitation}</p>
      <a class="github-star" href="https://github.com/stwater20/opencti-tutorial" target="_blank" rel="noopener noreferrer" aria-label="{star_label}"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9Z"/></svg><span>{star}</span></a>
      <a class="st-coffee" href="{'https://sectools.tw/en/support' if lang == 'en' else 'https://sectools.tw/support'}" target="_blank" rel="noopener noreferrer" aria-label="{coffee_label}"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 9h14v6a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6ZM17 10h2a3 3 0 0 1 0 6h-2M6 5V3m4 2V2m4 3V3"/></svg><span>{coffee}</span></a>
    </div>"""
