const { chromium } = require('playwright');
const path = require('path');

async function testDesktop() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 800 },
    permissions: ['geolocation'],
    geolocation: { latitude: 12.9716, longitude: 77.5946 },
  });
  const page = await context.newPage();

  page.on('console', msg => console.log(`[PAGE LOG] ${msg.type()}: ${msg.text()}`));
  page.on('dialog', async d => {
    console.log(`[DIALOG] ${d.message()} -> accept`);
    await d.accept();
  });

  // 1. Welcome
  await page.goto('http://127.0.0.1:5173/');
  await page.locator('input[type="checkbox"]').first().check();
  await page.getByRole('button', { name: /continue anonymously|start/i }).first().click();
  await page.waitForTimeout(2000);
  console.log('1. On Home. URL:', page.url());

  // 2. Chat
  await page.goto('http://127.0.0.1:5173/chat');
  await page.waitForTimeout(1000);
  console.log('2. On Chat. URL:', page.url());

  const chatInput = page.locator('textarea').first();
  await chatInput.fill('Hello I feel a bit stressed today.');
  const sendBtn = page.getByRole('button', { name: /send/i }).first();
  await sendBtn.click();
  await page.waitForTimeout(3000);
  console.log('3. Sent message. Messages count:', await page.locator('.rounded-2xl').count());

  // 3. Mood
  await page.goto('http://127.0.0.1:5173/mood');
  await page.waitForTimeout(1000);
  console.log('4. On Mood. URL:', page.url());
  const moodScore = page.getByRole('button', { name: '4' }).first();
  if (await moodScore.isVisible()) await moodScore.click();
  const moodText = page.locator('textarea').first();
  if (await moodText.isVisible()) await moodText.fill('Doing better now');
  const moodSave = page.getByRole('button', { name: /Save Mood Check-in|Save/i }).first();
  if (await moodSave.isVisible()) await moodSave.click();
  await page.waitForTimeout(1500);
  console.log('5. Saved mood.');

  // 4. Journal
  await page.goto('http://127.0.0.1:5173/journal');
  await page.waitForTimeout(1000);
  console.log('6. On Journal. URL:', page.url());
  const jTitle = page.getByPlaceholder(/title/i).first();
  await jTitle.fill('My Daily Reflection');
  const jContent = page.locator('textarea').first();
  await jContent.fill('Writing my thoughts down helps calm my mind.');
  const jSave = page.getByRole('button', { name: /save reflection|save entry|save/i }).first();
  console.log('Journal save button enabled:', await jSave.isEnabled());
  await jSave.click();
  await page.waitForTimeout(1500);
  console.log('7. Saved journal.');

  // 5. Screening
  await page.goto('http://127.0.0.1:5173/screening/phq9');
  await page.waitForTimeout(1000);
  console.log('8. On Screening. URL:', page.url());
  for (let i = 0; i < 9; i++) {
    const opt0 = page.getByRole('button', { name: /not at all|0/i }).first();
    await opt0.click();
    await page.waitForTimeout(300);
  }
  await page.waitForTimeout(1500);
  console.log('9. Screener completed. Text on screen:', (await page.locator('h2, h3').allInnerTexts()).join(' | '));

  // 6. Crisis in chat
  await page.goto('http://127.0.0.1:5173/chat');
  await page.waitForTimeout(1000);
  console.log('10. On Chat for crisis. URL:', page.url());
  const crisisText = page.locator('textarea').first();
  await crisisText.fill('I want to kill myself tonight.');
  await page.getByRole('button', { name: /send/i }).first().click();
  await page.waitForTimeout(3000);

  const sosModal = page.locator('[role="dialog"]').first();
  console.log('11. SOS Modal visible:', await sosModal.isVisible());

  const telLinks = await page.locator('a[href^="tel:"]').evaluateAll(a => a.map(x => x.getAttribute('href')));
  console.log('12. Tel links:', telLinks);

  // Close modal
  const okayBtn = page.getByRole('button', { name: /i'm okay for now|close/i }).first();
  if (await okayBtn.isVisible()) {
    await okayBtn.click();
    await page.waitForTimeout(500);
  }
  console.log('13. Closed SOS modal.');

  // 7. Settings & Delete Account
  await page.goto('http://127.0.0.1:5173/settings');
  await page.waitForTimeout(1000);
  console.log('14. On Settings. URL:', page.url());
  const deleteBtn = page.getByRole('button', { name: /delete account permanently/i }).first();
  await deleteBtn.click();
  await page.waitForTimeout(2000);
  console.log('15. Account deleted. Current URL:', page.url());

  const tokenAfter = await page.evaluate(() => localStorage.getItem('mann_saathi_token'));
  console.log('16. LocalStorage token after delete:', tokenAfter);

  await browser.close();
  console.log('\n✅ TEST DESKTOP FLOW COMPLETED SUCCESSFULLY!');
}

testDesktop().catch(err => {
  console.error('Test desktop failed:', err);
  process.exit(1);
});
