'use strict';

// Compare a structured claim with a fixed pair of published integer scores.
// Keep the fraction exact until rounding to the precision the writer supplied.
function checkDraft(raw, unit, row, mode, aggregation) {
  const text = raw.replace(/[０-９．％]/g, c => String.fromCharCode(c.charCodeAt(0) - 0xfee0)).trim();
  const match = /^(\d{1,6})(?:\.(\d{1,2}))?(?:\s*(%|个百分点))?$/.exec(text);
  if (!text) return {kind:'empty', message:'填入稿件中的数字，试试 13 或 16.67。'};
  if (!match) return {kind:'invalid', message:'请填一个非负数，最多六位整数、两位小数。'};
  if (match[3] && match[3] !== (unit === 'pp' ? '个百分点' : '%')) {
    return {kind:'invalid', message:'输入和所选单位不同。请只填数字，或切换单位。'};
  }
  const digits = (match[2] || '').length;
  const scale = 10 ** digits;
  const value = Number(match[1] + (match[2] || ''));
  const matches = (numerator, denominator) =>
    denominator > 0 && Math.floor((2 * numerator * scale + denominator) / (2 * denominator)) === value;
  const agrees = (stat, inPoints) => {
    const base = row['tuning_' + stat];
    const gap = row['ltc_' + stat] - base;
    return inPoints ? matches(gap, 1) : matches(100 * gap, base);
  };
  const points = unit === 'pp';
  const base = row['tuning_' + mode];
  const gap = row['ltc_' + mode] - base;
  const relative = row[mode === 'avg' ? 'tuning_average_relative_pct' : 'tuning_best_relative_pct'];
  if (!points && base === 0) {
    return {kind:'undefined', message:'基线为 0，无法计算相对增幅。请选“个百分点”。'};
  }
  if (agrees(mode, points)) {
    const exact = points || value * base === 100 * gap * scale;
    const precision = ['整数', '一位小数', '两位小数'][digits];
    const message = gap === 0 ? '这项任务持平，建议写“两者持平”。'
      : exact ? '与当前两格的复算结果相符。'
      : '按' + precision + '四舍五入后相符。建议加上“约”。';
    return {kind:'match', message};
  }
  if (agrees(mode, !points)) {
    return {kind:'unit', message:points
      ? '这个数对应相对增幅。两项成功率相差 ' + gap + ' 个百分点。'
      : '这个数是百分点差。相对增幅要除以基线 ' + base + '%，约为 ' + relative.toFixed(2) + '%。'};
  }
  if (agrees(mode === 'avg' ? 'best' : 'avg', points)) {
    return {kind:'stat', message:'这个数与' + (mode === 'avg' ? '最佳值' : '均值') + '相符。请核对稿件写的是哪种统计量。'};
  }
  if (points && aggregation && matches(Math.round(100 * aggregation.equal_gap_pp), 100)) {
    return {kind:'aggregation', message:'这个数符合六项等权平均。引用 All 列时应写 ' + gap + ' 个百分点。'};
  }
  if (aggregation && !points && value === 12 * scale) {
    return {kind:'different', message:'仅凭表中整数无法还原引言的 12%。最佳值和均值都相差 13 个百分点。'};
  }
  return {kind:'different', message:gap === 0 ? '两项成功率相同，这个任务没有提高。'
    : '按所选条件无法复算。' + (base < 20 ? '基线只有 ' + base + '%，相对变化会很大。'
      : '请核对任务名称、统计量和单位。')};
}

if (typeof module !== 'undefined') module.exports = checkDraft;
