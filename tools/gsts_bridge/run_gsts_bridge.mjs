import fs from 'node:fs';
import path from 'node:path';
import { parseArgs } from 'node:util';

import { writeGiaFromIrJsonFile, injectGilFile } from 'genshin-ts';
import { SERVER_EVENT_ZH_TO_EN, SERVER_F_ZH_TO_EN } from 'genshin-ts/definitions/zh_aliases';

const HAS_CJK_RE = /[\u3400-\u9fff]/u;

function toSnakeCase(value) {
  const text = String(value || '').trim();
  if (!text) {
    return '';
  }
  return text
    .replace(/([a-z0-9])([A-Z])/g, '$1_$2')
    .replace(/[\s\-/]+/g, '_')
    .replace(/__+/g, '_')
    .toLowerCase();
}

function normalizeNodeType(rawType, scope) {
  const nodeType = String(rawType || '').trim();
  if (!nodeType) {
    throw new Error('IR 中存在空的 node.type。');
  }

  if (scope === 'server') {
    const aliased = SERVER_EVENT_ZH_TO_EN[nodeType] || SERVER_F_ZH_TO_EN[nodeType];
    if (aliased) {
      return toSnakeCase(aliased);
    }
  }

  if (HAS_CJK_RE.test(nodeType)) {
    throw new Error(`缺少 genshin-ts 中文别名映射：${nodeType}`);
  }
  return toSnakeCase(nodeType);
}

function normalizePayload(input) {
  const payload = JSON.parse(JSON.stringify(input));
  const docs = Array.isArray(payload) ? payload : [payload];
  const rewrites = [];

  for (const doc of docs) {
    const scope = String(doc?.graph?.type || 'server').trim().toLowerCase() || 'server';
    const nodes = Array.isArray(doc?.nodes) ? doc.nodes : [];
    for (const node of nodes) {
      const before = String(node?.type || '').trim();
      const after = normalizeNodeType(before, scope);
      if (before !== after) {
        rewrites.push({ id: node?.id ?? null, from: before, to: after });
        node.type = after;
      }
    }
  }

  return { payload, rewrites };
}

function ensureParentDirectory(filePath) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
}

function writeJson(filePath, payload) {
  ensureParentDirectory(filePath);
  fs.writeFileSync(filePath, JSON.stringify(payload, null, 2), 'utf8');
}

function resolveMode(rawMode, hasGil) {
  const mode = String(rawMode || 'compile-inject').trim().toLowerCase() || 'compile-inject';
  if (!['compile', 'inject', 'compile-inject'].includes(mode)) {
    throw new Error(`不支持的 mode: ${mode}`);
  }
  if (hasGil || mode === 'compile') {
    return {
      requestedMode: mode,
      effectiveMode: mode,
      downgraded: false,
    };
  }
  return {
    requestedMode: mode,
    effectiveMode: 'compile',
    downgraded: true,
  };
}

function main() {
  const { values } = parseArgs({
    options: {
      ir: { type: 'string' },
      mode: { type: 'string', default: 'compile-inject' },
      gil: { type: 'string' },
      report: { type: 'string' },
      'target-id': { type: 'string' },
      'out-gia': { type: 'string' },
    },
    allowPositionals: false,
  });

  const rawIrPath = String(values.ir || '').trim();
  const rawReportPath = String(values.report || '').trim();
  const rawOutGiaPath = String(values['out-gia'] || '').trim();
  const irPath = rawIrPath ? path.resolve(rawIrPath) : '';
  const reportPath = rawReportPath ? path.resolve(rawReportPath) : '';
  const outGiaPath = rawOutGiaPath ? path.resolve(rawOutGiaPath) : '';
  const gilPath = values.gil ? path.resolve(String(values.gil)) : null;
  const targetId = values['target-id'] !== undefined ? Number.parseInt(String(values['target-id']), 10) : undefined;

  if (!rawIrPath) {
    throw new Error('缺少 --ir 参数。');
  }
  if (!fs.existsSync(irPath)) {
    throw new Error(`IR 文件不存在：${irPath}`);
  }
  if (!rawReportPath) {
    throw new Error('缺少 --report 参数。');
  }
  if (!rawOutGiaPath) {
    throw new Error('缺少 --out-gia 参数。');
  }
  if (values['target-id'] !== undefined && Number.isNaN(targetId)) {
    throw new Error(`无效的 --target-id：${values['target-id']}`);
  }

  const { requestedMode, effectiveMode, downgraded } = resolveMode(values.mode, Boolean(gilPath));
  const diagnostics = [];
  const warnings = [];
  const report = {
    ok: false,
    requested_mode: requestedMode,
    effective_mode: effectiveMode,
    ir_path: irPath,
    normalized_ir_path: '',
    gia_path: '',
    gil_path: gilPath,
    gil_out_path: '',
    target_id: targetId ?? null,
    diagnostics,
    warnings,
    rewrites: [],
  };

  try {
    console.log('[1/4] 加载 IR');
    const rawPayload = JSON.parse(fs.readFileSync(irPath, 'utf8'));
    if (downgraded) {
      warnings.push('未提供目标 .gil，已自动降级为仅编译 .gia。');
      console.log('未提供目标 .gil，已自动降级为仅编译 .gia。');
    }

    console.log('[2/4] 规范化节点类型');
    const normalized = normalizePayload(rawPayload);
    report.rewrites = normalized.rewrites;
    const normalizedIrPath = path.resolve(
      path.join(
        path.dirname(irPath),
        `${path.basename(irPath, path.extname(irPath))}.normalized${path.extname(irPath) || '.json'}`
      )
    );
    writeJson(normalizedIrPath, normalized.payload);
    report.normalized_ir_path = normalizedIrPath;
    diagnostics.push(`节点类型规范化完成：${normalized.rewrites.length} 处变更。`);

    console.log('[3/4] 编译 GIA');
    ensureParentDirectory(outGiaPath);
    const giaResults = writeGiaFromIrJsonFile(normalizedIrPath, outGiaPath);
    if (!Array.isArray(giaResults) || giaResults.length === 0) {
      throw new Error('genshin-ts 未生成任何 GIA 产物。');
    }
    const primaryGia = giaResults[0];
    report.gia_path = path.resolve(String(primaryGia.giaPath || outGiaPath));
    diagnostics.push(`GIA 编译完成：graphId=${primaryGia.graphId}`);

    console.log('[4/4] 注入 GIL');
    if (effectiveMode === 'compile') {
      diagnostics.push('当前模式为 compile，已跳过 GIL 注入。');
    } else {
      const injectResult = injectGilFile({
        gilPath,
        giaPath: report.gia_path,
        targetId,
        lang: 'zh-CN',
      });
      report.gil_out_path = path.resolve(String(injectResult.outPath || gilPath || ''));
      diagnostics.push(`GIL 注入完成：${report.gil_out_path}`);
    }

    report.ok = true;
    writeJson(reportPath, report);
  } catch (error) {
    diagnostics.push(String(error?.stack || error?.message || error));
    writeJson(reportPath, report);
    throw error;
  }
}

try {
  main();
} catch (error) {
  console.error(String(error?.stack || error?.message || error));
  process.exit(1);
}
