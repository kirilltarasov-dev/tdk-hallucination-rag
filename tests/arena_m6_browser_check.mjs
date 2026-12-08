/** M6 read-only browser acceptance; never invokes inference. */
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';

if (!process.env.TDK_PLAYWRIGHT_MODULE || !process.env.TDK_BROWSER_EXECUTABLE)
  throw new Error('Set installed Playwright and Chromium paths.');
const {chromium} = await import(process.env.TDK_PLAYWRIGHT_MODULE);
const output = path.resolve('results/demo/arena_m6_acceptance', crypto.randomUUID());
await fs.mkdir(output, {recursive:true});
const sha = data => crypto.createHash('sha256').update(data).digest('hex');
async function snapshot(folder) {
  const files = {};
  for (const entry of await fs.readdir(folder, {withFileTypes:true}).catch(e => {
    if (e.code === 'ENOENT') return []; throw e;
  })) {
    const file = path.join(folder, entry.name);
    if (entry.isDirectory()) Object.assign(files, await snapshot(file));
    else if (entry.isFile()) files[file] = sha(await fs.readFile(file));
  }
  return files;
}
async function protectedState() {
  return Object.assign({}, ...await Promise.all(
    ['results/raw/exp057', 'results/arena_runs', 'results/arena_state'].map(snapshot)));
}
const before = await protectedState();
const browser = await chromium.launch({headless:true, executablePath:process.env.TDK_BROWSER_EXECUTABLE});
const errors = [];
const baseURL = process.env.TDK_ARENA_URL || 'http://127.0.0.1:8501';
async function science(page) {
  await page.goto(baseURL);
  const radio = page.getByRole('radio', {name:'Scientific evidence', exact:true});
  await radio.focus(); await radio.press('Space');
  await page.getByRole('heading', {name:'When verification withholds an answer', exact:true}).waitFor();
  await page.getByRole('button', {name:'Download scientific case and raw calls', exact:true}).waitFor();
}
async function select(page, label, option) {
  const input = page.getByRole('combobox', {name:label, exact:true});
  await input.scrollIntoViewIfNeeded(); await input.click();
  await page.getByRole('option', {name:option, exact:true}).click();
}
try {
  const page = await browser.newPage({viewport:{width:1440,height:1120}, acceptDownloads:true});
  page.on('pageerror', e => errors.push(e.message));
  await science(page);
  await page.screenshot({path:path.join(output,'overview.png')});
  assert.match(await page.locator('[data-testid="stMetricValue"]').first().innerText(), /20\s*\/\s*56/);
  assert.equal(await page.getByRole('button', {name:'Run three systems locally', exact:true}).count(), 0);
  const groups = [
    ['Correct decision retained (20)', 'E057-7961', '20 of 204'],
    ['Correct decision withheld (36)', 'E057-5313', '36 of 204'],
    ['Wrong decision withheld (24)', 'E057-3423', '24 of 204'],
    ['Wrong decision retained (1)', 'E057-4531', '1 of 204'],
    ['Baseline already abstained (123)', 'E057-10939', '123 of 204'],
  ];
  for (const [label, id, count] of groups) {
    await select(page, 'Outcome group', label);
    await page.locator('.hero').filter({hasText:id}).waitFor();
    await page.getByText(count+' recorded pairs', {exact:false}).waitFor();
    assert.equal(await page.locator('[data-testid="stException"]').count(), 0);
    assert.match(await page.locator('[data-testid="stMetricValue"]').first().innerText(), /20\s*\/\s*56/);
  }
  await select(page, 'Outcome group', 'Correct decision withheld (36)');
  await page.locator('.hero').filter({hasText:'E057-5313'}).waitFor();
  await page.getByText('A correct decisive answer was lost, according to the benchmark annotation.', {exact:true}).waitFor();
  assert.deepEqual(await page.locator('.trace-step .value').allTextContents(),
    ['SUPPORT','INSUFFICIENT','INSUFFICIENT']);
  await page.getByRole('heading', {name:'Inspect a recorded pair', exact:true}).scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(output,'correct_withheld.png'),fullPage:true});
  await select(page, 'Outcome group', 'Wrong decision retained (1)');
  await page.locator('.hero').filter({hasText:'E057-4531'}).waitFor();
  await page.getByText('Both models agreed, but the released label disagrees with the benchmark annotation.', {exact:true}).waitFor();
  const pending = page.waitForEvent('download');
  await page.getByRole('button', {name:'Download scientific case and raw calls', exact:true}).click();
  const download = await pending;
  const target = path.join(output,'case_export.json'); await download.saveAs(target);
  const exported = JSON.parse(await fs.readFile(target,'utf8'));
  assert.equal(exported.case.case_id,'E057-4531');
  assert.equal(exported.new_model_calls,0);
  assert.equal(exported.case.original_nli_call.mapped_label,'CONTRADICT');
  assert.equal(exported.case.gold_label,'SUPPORT');
  const raw = (await fs.readFile('results/raw/exp057/generator.jsonl','utf8')).trim().split('\n').map(JSON.parse);
  assert.deepEqual(exported.case.original_generator_call, raw.find(r=>r.case_id==='E057-4531'));
  await page.screenshot({path:path.join(output,'wrong_retained.png'),fullPage:true});
  await select(page, 'Outcome group', 'All recorded pairs (204)');
  await page.getByText('204 of 204 recorded pairs', {exact:false}).waitFor();
  const selector = page.getByRole('combobox',{name:'Scientific case',exact:true});
  await selector.click(); await selector.fill('E057-4531');
  await page.getByRole('option',{name:/E057-4531/}).click();
  await page.locator('.hero').filter({hasText:'E057-4531'}).waitFor();
  const radio = page.getByRole('radio',{name:'Recorded experiment',exact:true});
  await radio.focus(); await radio.press('Space');
  await page.locator('.hero').filter({hasText:'E044-005'}).waitFor();
  assert.equal(await page.locator('.answer-card').count(),3);

  const mobile = await browser.newPage({viewport:{width:390,height:844}});
  mobile.on('pageerror', e=>errors.push(e.message));
  // Select mode, resize and explicitly close the sidebar as a phone user would.
  await mobile.setViewportSize({width:1280,height:900});
  await science(mobile);
  await select(mobile,'Outcome group','Wrong decision retained (1)');
  await mobile.locator('.hero').filter({hasText:'E057-4531'}).waitFor();
  await mobile.setViewportSize({width:390,height:844});
  const collapse = mobile.getByRole('button',{name:'Close sidebar',exact:true});
  if (await collapse.isVisible()) await collapse.click();
  await mobile.waitForFunction(() => {
    const sidebar = document.querySelector('[data-testid="stSidebar"]');
    return sidebar?.getAttribute('data-collapsed') === 'true'
      && sidebar.getBoundingClientRect().right <= 1;
  });
  await mobile.locator('.hero').scrollIntoViewIfNeeded();
  assert.equal(await mobile.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.equal(await mobile.locator('[data-testid="stException"]').count(),0);
  await mobile.screenshot({path:path.join(output,'mobile.png'),fullPage:true});
  assert.deepEqual(errors,[]);
  assert.deepEqual(await protectedState(),before);
  const sources = ['demo/app.py','demo/scientific_panel.py','src/arena/scientific_replay.py',
    'tests/test_arena_scientific.py','tests/arena_m6_browser_check.mjs','demo/M6_SPEC.md'];
  const hashes = Object.fromEntries(await Promise.all(sources.map(async f=>[f,sha(await fs.readFile(f))])));
  const report = {status:'passed',kind:'software_acceptance',date:new Date().toISOString(),
    new_model_calls:0, scope:'Recorded EXP-057 UI, not efficacy or audience validation',
    checks:['five groups','unchanged population totals','correct answer loss','wrong agreed release',
      'verbatim raw export','individual selection','fictional mode regression','mobile page width',
      'no browser exceptions','raw logs and demo ledger byte unchanged'],source_sha256:hashes};
  await fs.writeFile(path.join(output,'browser.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify({...report,evidence_directory:output}));
} finally { await browser.close(); }
