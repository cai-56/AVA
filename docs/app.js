'use strict';

// The published data comes from the same SQL that runs in the case directory.
const id = key => document.getElementById(key);
const source = `https://github.com/cai-56/AVA/blob/${audit.revision}/examples/industry-cases/paper-citation-audit`;
const tasks = ['All', 'Pick', 'Clean', 'Heat', 'Cool', 'Look', 'Pick 2'];
const views = ['compare', 'misquote', 'timeline'];
const nav = [...document.querySelectorAll('nav a')];
const labels = ['核对数字', '模拟错引', '回放公告'];
const icon = name => `<svg aria-hidden="true" class="icon"><use href="#${name}"/></svg>`;
const link = (url, text) => `<a target="_blank" rel="noopener noreferrer" href="${url}">${text}${icon('out')}</a>`;
const signed = n => n > 0 ? `+${n}` : String(n);
const baseline = 'ReAct-Tuning';
const intro = [id('headline').innerHTML, id('lead').innerHTML];
let view, task, second, altered;
let copyTimer;

function readSelection() {
  const [section, mode, row, state] = location.hash.slice(1).split('/');
  view = views.includes(section) ? section : 'compare';
  task = tasks.find(name => name.replace(' ', '-') === row) || 'All';
  second = view === 'timeline' ? mode === 'latest' : mode === 'avg';
  altered = state !== 'clean';
  render();
}

function update() {
  const mode = view === 'timeline' ? (second ? 'latest' : 'past') : (second ? 'avg' : 'best');
  const tail = view === 'timeline' ? '' : '/' + task.replace(' ', '-') + (view === 'misquote' && !altered ? '/clean' : '');
  history.replaceState(null, '', `#${view}/${mode}${tail}`);
  render();
}

function choose(name, focus = false) {
  task = name;
  update();
  if (focus) id('rows').querySelector('[aria-pressed=true]').focus({preventScroll:true});
}

function drawRows(mode) {
  const mismatch = view === 'misquote';
  const list = id('rows');
  id('legend').innerHTML = mismatch ?
    '<div class="grid fault"><span>任务</span><span>原表</span><span>转载副本</span><span>来源核对</span></div>' :
    '<div class="grid"><span>任务</span><span></span><span class="dot">LTC</span><span class="dot orange">ReAct-Tuning</span><span>差值</span></div>';
  list.replaceChildren();
  tasks.forEach((name, i) => {
    const {values, faults} = audit.tasks[name];
    const active = name === task;
    const button = document.createElement('button');
    button.className = mismatch ? 'grid fault' : 'grid';
    button.setAttribute('aria-pressed', String(active));
    button.tabIndex = active ? 0 : -1;
    const stat = second ? '均值' : '最佳';
    if (mismatch) {
      const pair = faults[mode];
      const changed = active && altered;
      const quote = changed ? pair.quote : pair.source;
      const status = changed ? '有差异' : '相符';
      button.classList.toggle('changed', changed);
      button.innerHTML = `<span>${name}</span><span>${pair.source}%</span><span>${quote}%</span><strong>${status}</strong>`;
      button.setAttribute('aria-label', `${name} ${stat}，原表 ${pair.source}%，转载副本 ${quote}%，${status}`);
    } else {
      const ltc = values['ltc_' + mode], base = values['tuning_' + mode];
      const gap = second ? values.tuning_average_gap_pp : values.tuning_best_gap_pp;
      button.innerHTML = `<span>${name}</span><span aria-hidden="true" class="bars"><i><b style="width:${ltc}%"></b></i><i><b style="width:${base}%"></b></i></span>
        <span>${ltc}%</span><span>${base}%</span><strong>${signed(gap)}</strong>`;
      button.setAttribute('aria-label', `${name} ${stat}，LTC ${ltc}%，${baseline} ${base}%，相差 ${gap} 个百分点`);
    }
    button.addEventListener('click', () => choose(name, true));
    button.addEventListener('keydown', event => {
      const next = {ArrowDown:i+1, ArrowUp:i-1, Home:0, End:tasks.length-1}[event.key];
      if (next === undefined) return;
      event.preventDefault();
      if (tasks[next]) choose(tasks[next], true);
    });
    list.append(button);
  });
}

function compare(mode) {
  id('headline').innerHTML = intro[0];
  id('lead').innerHTML = intro[1];
  id('chartTitle').textContent = 'ALFWorld 成功率';
  id('hint').innerHTML = '点选任务查看原表。差值单位为百分点，All 取表中总成绩。';
  const {values, links} = audit.tasks[task];
  const ltc = values['ltc_' + mode], base = values['tuning_' + mode];
  const gap = second ? values.tuning_average_gap_pp : values.tuning_best_gap_pp;
  const relative = second ? values.tuning_average_relative_pct : values.tuning_best_relative_pct;
  const stat = second ? '三次试验的均值' : '三次试验的最佳值';
  const name = task === 'All' ? '总成绩' : task + ' 任务';
  const advice = task === 'All'
    ? '两种统计量都相差 13 个百分点。分母从 78 换成 77，相对增幅也随之变化。仅凭表中整数，无法还原引言的 12%。'
    : gap === 0 ? '这个分项打平。总成绩的差距没有出现在每个任务上。'
      : `这里比较同一任务的${stat}。${base < 20 ? '基线很低，小分母会放大相对变化，建议同时列出两项成绩。' : '引用时请标明任务名称，避免把分项结果当成总成绩。'}`;
  id('detail').innerHTML = `
    <h2>${name} · ${second ? '均值' : '最佳值'}</h2>
    <div class="big">${signed(gap)}<span>个百分点</span></div>
    <p class="formula">${ltc}% − ${base}%</p>
    <div class="metric"><span>相对增幅 <b>${relative.toFixed(2)}%</b></span><span>${gap} ÷ ${base} × 100%</span></div>
    <p>${advice}</p>
    <div class="sourceLinks">${link(links['ltc_'+mode], 'LTC 原表')}${link(links['tuning_'+mode], '微调基线原表')}</div>`;
  id('caption').textContent = '建议写法';
  const setting = task === 'All' ? '在 ALFWorld 上' : `在 ALFWorld 的 ${task} 任务上`;
  id('sentence').textContent = `据 Wang 等人表 1，${setting}，基于 Llama-7B 微调的 LTC 和 ReAct-Tuning 在三次试验中的${second ? '平均' : '最佳'}成功率分别为 ${ltc}% 和 ${base}%${gap === 0 ? '，两者持平' : `，相差 ${gap} 个百分点`}。`;
  id('sourceNote').innerHTML = '数据来自 Wang 等人表 1 · ' + link('./demo.html', '查看全部 35 个差值');
}

function misquote(mode) {
  id('headline').innerHTML = '错引 <em>1</em> 个数，影响多大？';
  id('lead').innerHTML = 'Wang 表 1 转载了 Yao 表 3 的两行 ReAct 成绩。选一个任务，每次只改转载副本的一格，核查用到它的结论。';
  id('chartTitle').textContent = 'ReAct 转载核对';
  id('hint').textContent = '原版 ReAct 取六套提示的成绩。每次切换任务，其他行恢复原值。';
  const {values, links, faults} = audit.tasks[task];
  const trial = faults[mode], row = altered ? trial.values : values;
  const stat = second ? '均值' : '最佳值';
  const changed = row.status === 'needs_review';
  const invalid = [row.best_gap_pp, row.average_gap_pp, row.mixed_gap_pp].filter(x => x === null).length;
  const naive = row['ltc_' + mode] - trial.quote;
  const verified = second ? values.average_gap_pp : values.best_gap_pp;
  const control = second ? row.tuning_average_gap_pp : row.tuning_best_gap_pp;
  const display = changed ? `${trial.source}% → ${trial.quote}%` : `${trial.source}% = ${trial.source}%`;
  const message = changed
    ? `直接相减会得到 ${row['ltc_' + mode]} − ${trial.quote} = ${naive}，正确差值为 ${verified} 个百分点。${second ? '均值对均值、最佳对均值的差值' : '最佳对最佳的差值'}已留空。`
    : `原表和转载值相符。用 LTC 的${stat}减去 ReAct 的${stat}，差值为 ${verified} 个百分点。`;
  id('detail').innerHTML = `
    <h2>${task} · ${stat} · ${changed ? '模拟错引' : '已还原'}</h2>
    <div class="big status ${changed ? 'warning' : ''}">${display}</div>
    <div class="state">${changed ? trial.status : 'match'} · ${row.status}</div>
    <div class="metric"><span>留空的差值 <b>${invalid} 项</b></span><span>该任务共 5 项</span></div>
    <p>${message}${control ? '与微调基线仍相差 ' + control + ' 个百分点。' : '与微调基线仍然打平。'}</p>
    <button id="repair">${changed ? '还原转载值' : '模拟错引'}</button>
    <div class="sourceLinks">${link(links['yao_'+mode], 'Yao 原表')}${link(links['react_'+mode], 'Wang 转载位置')}</div>`;
  id('repair').onclick = () => {
    altered = !altered;
    update();
    id('repair').focus({preventScroll:true});
  };
  id('caption').textContent = '核查记录';
  id('sentence').textContent = `${task} 的 ReAct ${stat}在原表中为 ${trial.source}%。${changed ? `将测试副本改成 ${trial.quote}% 后，AVA 标出这处差异，暂停计算依赖它的 ${invalid} 个差值。` : `转载副本已恢复为 ${trial.source}%，相应差值可以重新计算。`}真实论文中的 14 处转载值均与原表相符。`;
  id('sourceNote').innerHTML = '回放 14 次独立测试 · ' + link(source + '/queries/07-agent-baseline-source.sql', '来源查询') + ' · ' + link(source + '/queries/08-agent-baseline-comparison.sql', '差值查询');
}

function timeline() {
  const {notice, coverage, paper} = audit;
  id('headline').innerHTML = '换个日期，结论会变吗？';
  id('lead').textContent = `三篇论文的 ${coverage.reference_rows} 条书目中，${coverage.body_located_rows} 条能定位到正文。固定 2019 年论文的第 10 条书目，回看两个核查日能查到的公告。`;
  id('chartTitle').textContent = '期刊公告时间线';
  id('legend').textContent = '切换核查日，比较同一 DOI 的公告状态。';
  const date = second ? notice.after_date : notice.before_date;
  const status = second ? notice.after_status : notice.before_status;
  const events = second ? notice.after_notice_events : notice.before_notice_events;
  const retracted = status === 'retracted';
  const description = retracted ? '被引论文已撤稿' : '期刊已发关切声明';
  id('history').innerHTML = notice.after_notice_events.map(ev => {
    const visible = events.some(e => e.record_id === ev.record_id);
    const title = ev.notice_type === 'Retraction' ? '正式撤稿公告' : '期刊关切声明';
    return `<div class="event ${visible ? '' : 'later'}">
      <time>${ev.notice_date}</time><span>  ·  ${visible ? '已发布' : '当时尚未发布'}</span>
      <h3>${link('https://doi.org/'+ev.notice_doi, title)}</h3>
      <p>Retraction Watch 记录 ${ev.record_id}</p>
    </div>`;
  }).join('');
  id('hint').innerHTML = '被引论文 DOI · ' + link('https://doi.org/'+notice.doi, notice.doi);
  id('detail').innerHTML = `
    <h2>核查日 · ${date}</h2>
    <div class="big status ${retracted ? 'warning' : ''}">${description}</div>
    <div class="state">${status}</div>
    <div class="metric"><span>当时可见 <b>${events.length} 份公告</b></span></div>
    <p>${retracted ? '回到 2019 年论文引言，作者引用这项工作是为了举例说明既有研究的撤稿情况。判断引用是否恰当，还要读上下文。' : '此时只能查到关切声明。将核查日切换到第二个日期，可见此后新增的正式撤稿公告。'}</p>
    <div class="sourceLinks">${link(paper.citing_paragraph_url, '引言段落')}${link(paper.reference_entry_url, paper.reference_label)}</div>`;
  id('caption').textContent = '核查记录';
  id('sentence').textContent = `截至 ${date}，${description}。${retracted ? '正式撤稿日期为 ' + notice.after_first_retraction + '。' : '截至该日尚无正式撤稿公告。'}2019 年论文的第 10 条参考文献指向该研究，在引言中出现 ${notice.body_xref_count} 次。`;
  id('sourceNote').innerHTML = 'Retraction Watch · 2026-12-02 快照 · ' + link(source + '/WALKTHROUGH.md', '查看核查清单');
}

function render() {
  const index = views.indexOf(view);
  nav.forEach((a, i) => i === index ? a.setAttribute('aria-current','page') : a.removeAttribute('aria-current'));
  const dated = view === 'timeline';
  const mode = second ? 'avg' : 'best';
  id('switch').setAttribute('aria-label', dated ? '核查日' : '统计量');
  id('first').textContent = dated ? audit.notice.before_date : '最佳值';
  id('second').textContent = dated ? audit.notice.after_date : '均值';
  id('first').setAttribute('aria-pressed', String(!second));
  id('second').setAttribute('aria-pressed', String(second));
  id('rows').hidden = dated;
  id('history').hidden = !dated;
  if (!dated) drawRows(mode);
  [compare, misquote, timeline][index](mode);
  document.title = `${labels[index]} · 投稿前的论文引用核查`;
  const next = (index + 1) % views.length;
  id('next').href = '#' + views[next];
  id('next').innerHTML = (next ? '下一步，' : '返回') + labels[next] + icon('arrow');
  clearTimeout(copyTimer);
  id('copyText').querySelector('span').textContent = '复制文字';
}

id('first').onclick = () => { second = false; update(); };
id('second').onclick = () => { second = true; update(); };
id('copyText').onclick = async () => {
  const p = id('sentence');
  const sentence = p.textContent;
  const label = id('copyText').querySelector('span');
  try {
    await navigator.clipboard.writeText(sentence);
    if (p.textContent !== sentence) return;
    label.textContent = '已复制';
  } catch {
    if (p.textContent !== sentence) return;
    const range = document.createRange();
    range.selectNodeContents(p);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    label.textContent = '已选中，请手动复制';
  }
  clearTimeout(copyTimer);
  copyTimer = setTimeout(() => { label.textContent = '复制文字'; }, 3000);
};
for (const anchor of document.querySelectorAll('a[href^="https:"]')) {
  anchor.target = '_blank';
  anchor.rel = 'noopener noreferrer';
}
window.addEventListener('hashchange', () => {readSelection(); window.scrollTo(0,0);});
readSelection();
id('interactive').hidden = false;
