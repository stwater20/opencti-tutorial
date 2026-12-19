"""Render two views of the same documented MITRE relationship, without scripting."""


def topic_example(lang='zh-Hant'):
    en = lang == 'en'
    title = 'How does Stuxnet relate to T0836?' if en else 'Stuxnet 和 T0836 有什麼關係？'
    legend = 'View this relationship as' if en else '切換關係圖的讀法'
    lead = ('Switch views to see how the same relationship is stored and what the evidence supports.'
            if en else '切換下方兩種讀法，先看資料怎麼連起來，再看這條線能支持什麼結論。')
    stix = ('Follow <code>source_ref</code> to the malware and <code>target_ref</code> to the technique. Each field holds a full STIX ID. The diagram shows the object types and names those IDs resolve to.'
            if en else '沿著 <code>source_ref</code> 找到惡意程式，再沿著 <code>target_ref</code> 找到它使用的技術。兩個欄位都存放完整的 STIX ID。圖中顯示的是查回來的物件類型與名稱。')
    attack = ('S0603 identifies the software. T0836 identifies the technique under Impair Process Control. The source documents a known behavior. Establishing whether it occurred at your site requires local evidence.'
              if en else 'S0603 是軟體編號，T0836 是「干擾製程控制」戰術下的一項技術。公開研究記載了 Stuxnet 曾修改設備參數。要判斷現場是否發生過同樣的事，還得查設備紀錄。')
    def view(key, source, verb, target, note, chapter, action):
        return f"""<div class="topic-view" id="view-{key}">
        <div class="topic-graph">
          <div class="topic-node"><span>{source[0]}</span><strong>Stuxnet</strong><small>{source[1]}</small></div>
          <div class="topic-edge"><span>{verb}</span><strong>uses</strong></div>
          <div class="topic-node"><span>{target[0]}</span><strong>Modify Parameter</strong><small>{target[1]}</small></div>
        </div>
        <p>{note}</p><a class="topic-next" href="chapters/{chapter}.html">{action} <span aria-hidden="true">→</span></a>
      </div>"""
    stix_view = view('stix', ('source_ref','malware'), 'relationship_type', ('target_ref','attack-pattern'),
                     stix, '23-stix', 'Read the STIX 2.1 tutorial' if en else '跟著範例讀懂 STIX 2.1')
    attack_view = view('attack', ('S0603','Malware' if en else '惡意程式'), 'Relationship' if en else '使用關係',
                       ('T0836', 'ICS technique' if en else '工控技術'), attack, '24-mitre-attack',
                       'Explore MITRE ATT&amp;CK®' if en else '跟著案例查證 MITRE ATT&amp;CK® 技術')
    return f"""<section id="stix-attack" class="topics" aria-labelledby="topic-title">
      <div class="section-kicker">{'OpenCTI case study' if en else 'OpenCTI 關係圖實例'}</div>
      <h2 id="topic-title">{title}</h2>
      <p>{lead}</p>
      <fieldset>
        <legend>{legend}</legend>
        <input type="radio" name="topic" id="pick-stix" aria-controls="view-stix" checked>
        <label for="pick-stix">STIX 2.1</label>
        <input type="radio" name="topic" id="pick-attack" aria-controls="view-attack">
        <label for="pick-attack">MITRE ATT&amp;CK®</label>
        {stix_view}
        {attack_view}
      </fieldset>
      <div class="topic-source"><span>MITRE ATT&amp;CK® · ICS 19.1</span>
        <a href="chapters/02-docker.html#docker-reproduce">{'Reproduce this in Docker' if en else '用 Docker 重現這筆資料'}</a>
        <a href="chapters/21-open-source-intelligence.html#mitre-expanded-verify">{'Check the OpenCTI import' if en else '核對 OpenCTI 匯入結果'}</a>
        <a href="https://attack.mitre.org/techniques/T0836/">{'Official T0836 entry' if en else '查閱 T0836 官方資料'}</a>
      </div>
    </section>"""
