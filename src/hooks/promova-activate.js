#!/usr/bin/env node

const fs = require('node:fs');
const path = require('node:path');

// Claude Code caps hook stdout at 10,000 characters. Anything above that is
// written to a file and replaced by a preview, which defeats the hook.
const MAX_CHARS = 9500;

const GLOSSARY_FILE = 'promova-glossary.md';

// A stdin that stays open must not hold the hook until its timeout.
const STDIN_WAIT_MS = 1000;

const FALLBACK_CONTEXT = `PROMOVA SKILL ACTIVE AUTOMATICALLY

Write text that a reader outside the field understands on one read, in English or in Ukrainian. Fidelity to the source comes before style. Do not change code, identifiers, commands, file paths, or quoted errors. Do not change or invent facts: the actor, numbers, limits, conditions, and negations come only from the source. Modals and hedges follow the rules of each language. To write, rewrite, or check a document, use the promova skill first (the Skill tool). The skill loads the full rules and the rules of each language.`;

const HEADER = [
  'PROMOVA SKILL ACTIVE AUTOMATICALLY',
  '',
  'To write, rewrite, or check a document in English or Ukrainian, use the promova skill first (the Skill tool). The skill loads the full rules and the rules of each language. For a chat reply, follow the rules below.',
  '',
].join('\n');

function candidates(pluginRoot, hookDirectory, relative) {
  const roots = [];
  if (pluginRoot) {
    roots.push(pluginRoot);
  }
  roots.push(path.join(hookDirectory, '..', '..'), path.join(hookDirectory, '..'));
  return roots.map((root) => path.join(root, ...relative));
}

function promptCandidates(pluginRoot, hookDirectory) {
  return candidates(pluginRoot, hookDirectory, ['prompts', 'system-prompt.md']);
}

function readFirstFile(list) {
  for (const candidate of list) {
    try {
      return fs.readFileSync(candidate, 'utf8');
    } catch (error) {
      // Missing, unreadable, or a directory: try the next candidate.
    }
  }
  return '';
}

function stripFrontmatter(content) {
  return content.replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n?/, '');
}

// prompts/system-prompt.md is a page for people: a title, a paragraph that says
// where to paste the block, the rule block between two "---" lines, then a
// word-budget variant. The model gets the fenced block only.
function ruleBlock(content) {
  const fence = /^---[ \t]*\r?$/m;
  const first = content.search(fence);
  if (first === -1) {
    return content;
  }
  const rest = content.slice(first).replace(fence, '');
  const second = rest.search(fence);
  return second === -1 ? rest : rest.slice(0, second);
}

function buildContext(promptText) {
  if (!promptText) {
    return FALLBACK_CONTEXT;
  }
  const out = HEADER + ruleBlock(stripFrontmatter(promptText)).trim();
  if (out.length > MAX_CHARS) {
    process.stderr.write(`promova hook: payload is ${out.length} characters, over the ${MAX_CHARS} cap; sending the fallback ruleset\n`);
    return FALLBACK_CONTEXT;
  }
  return out;
}

// The first prompt candidate with text, with the plugin root it was found under.
function findPrompt(list) {
  for (const candidate of list) {
    const text = readFirstFile([candidate]);
    if (text) {
      return { root: path.dirname(path.dirname(candidate)), text };
    }
  }
  return null;
}

// Calls done with the session directory from the hook event on stdin, else with the process directory.
function eventCwd(done) {
  if (process.stdin.isTTY) {
    done(process.cwd());
    return;
  }
  let data = '';
  let finished = false;
  const finish = () => {
    if (finished) {
      return;
    }
    finished = true;
    clearTimeout(timer);
    process.stdin.destroy();
    let cwd = '';
    try {
      const event = JSON.parse(data);
      cwd = event && typeof event.cwd === 'string' ? event.cwd : '';
    } catch (error) {
      // No event, or not JSON: use the process directory.
    }
    done(cwd || process.cwd());
  };
  const timer = setTimeout(finish, STDIN_WAIT_MS);
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', (chunk) => {
    data += chunk;
  });
  process.stdin.on('end', finish);
  process.stdin.on('error', finish);
}

function nonEmptyFile(file) {
  try {
    const stat = fs.statSync(file);
    return stat.isFile() && stat.size > 0;
  } catch (error) {
    return false;
  }
}

// One line that tells the model how to load the glossary, or '' when no glossary file exists.
// The hook framework does not substitute variables in stdout, so the paths are absolute.
function glossaryPointer(root, cwd, dataDir) {
  const project = path.join(cwd, '.claude', GLOSSARY_FILE);
  const user = dataDir ? path.join(dataDir, GLOSSARY_FILE) : '';
  if (!nonEmptyFile(project) && !(user && nonEmptyFile(user))) {
    return '';
  }
  const script = path.join(root, 'scripts', 'glossary.py');
  const dataArg = dataDir ? ` "${path.resolve(dataDir)}"` : '';
  return `Glossary: before you write or rewrite text, run python3 "${script}" --merged${dataArg} and apply its replacements.`;
}

function main() {
  if (process.env.EVAL_PROMOVA_HOOKS === '0') {
    return;
  }
  const pluginRoot = process.env.PLUGIN_ROOT || process.env.CLAUDE_PLUGIN_ROOT;
  const found = findPrompt(promptCandidates(pluginRoot, __dirname));
  const out = buildContext(found ? found.text : '');
  if (out === FALLBACK_CONTEXT) {
    process.stdout.write(out);
    return;
  }
  eventCwd((cwd) => {
    const pointer = glossaryPointer(found.root, cwd, process.env.CLAUDE_PLUGIN_DATA || '');
    const full = pointer ? `${out}\n\n${pointer}` : out;
    if (full.length > MAX_CHARS) {
      process.stderr.write(`promova hook: payload is ${full.length} characters, over the ${MAX_CHARS} cap; sending the fallback ruleset\n`);
      process.stdout.write(FALLBACK_CONTEXT);
      return;
    }
    process.stdout.write(full);
  });
}

if (require.main === module) {
  main();
}

module.exports = {
  FALLBACK_CONTEXT,
  MAX_CHARS,
  buildContext,
  promptCandidates,
  readFirstFile,
  ruleBlock,
  stripFrontmatter,
};
