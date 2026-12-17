const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const SCREENSHOT_DIR = path.join(__dirname, 'screenshots');
if (!fs.existsSync(SCREENSHOT_DIR)) {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
}

const VIEWPORTS = [
  { name: 'mobile_360', width: 360, height: 640 },
  { name: 'tablet_768', width: 768, height: 1024 },
  { name: 'desktop_1280', width: 1280, height: 800 },
  { name: 'desktop_1920', width: 1920, height: 1080 },
];

async function run() {
  console.log('Starting Playwright Responsive Verification...');
  const browser = await chromium.launch({ headless: true });
  const results = [];

  for (const vp of VIEWPORTS) {
    console.log(`\n=== Testing Viewport: ${vp.name} (${vp.width}x${vp.height}) ===`);
    const context = await browser.newContext({
      viewport: { width: vp.width, height: vp.height },
      deviceScaleFactor: 1,
    });
    const page = await context.newPage();

    // 1. Welcome Page
    await page.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);

    // Check horizontal scrollbar
    const hasHorizontalOverflowWelcome = await page.evaluate(() => {
      return document.documentElement.scrollWidth > window.innerWidth;
    });

    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_1_welcome.png`), fullPage: false });
    console.log(`[${vp.name}] Welcome screenshot saved. Horizontal overflow: ${hasHorizontalOverflowWelcome}`);

    // Consent checkbox & Guest login
    const consentCheckbox = await page.locator('input[type="checkbox"]');
    if (await consentCheckbox.count() > 0) {
      await consentCheckbox.first().check();
    }
    
    // Click Guest login
    const guestBtn = page.getByRole('button', { name: /continue anonymously|start/i });
    if (await guestBtn.count() > 0) {
      await guestBtn.first().click();
      await page.waitForTimeout(2000);
    }

    // 2. Home Page
    await page.waitForURL('**/home', { timeout: 10000 }).catch(() => {});
    await page.waitForTimeout(1000);

    const hasHorizontalOverflowHome = await page.evaluate(() => {
      return document.documentElement.scrollWidth > window.innerWidth;
    });

    // Verify navigation elements
    const sidebar = page.locator('aside');
    const bottomNav = page.locator('nav').filter({ hasText: /home|companion/i }).last();

    const sidebarVisible = await sidebar.isVisible().catch(() => false);
    const bottomNavVisible = await bottomNav.isVisible().catch(() => false);

    console.log(`[${vp.name}] Home: Sidebar visible: ${sidebarVisible}, BottomNav visible: ${bottomNavVisible}, Overflow: ${hasHorizontalOverflowHome}`);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_2_home.png`), fullPage: false });

    // 3. Companion (Chat) Page
    await page.goto('http://127.0.0.1:5173/chat', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    const chatOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    console.log(`[${vp.name}] Chat: Overflow: ${chatOverflow}`);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_3_chat.png`), fullPage: false });

    // 4. Journal Page
    await page.goto('http://127.0.0.1:5173/journal', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    const journalOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    console.log(`[${vp.name}] Journal: Overflow: ${journalOverflow}`);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_4_journal.png`), fullPage: false });

    // 5. Mood Page
    await page.goto('http://127.0.0.1:5173/mood', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    const moodOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    console.log(`[${vp.name}] Mood: Overflow: ${moodOverflow}`);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_5_mood.png`), fullPage: false });

    // 6. Resources Page
    await page.goto('http://127.0.0.1:5173/resources', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    const resourcesOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    console.log(`[${vp.name}] Resources: Overflow: ${resourcesOverflow}`);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_6_resources.png`), fullPage: false });

    // 7. Settings Page
    await page.goto('http://127.0.0.1:5173/settings', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    const settingsOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    console.log(`[${vp.name}] Settings: Overflow: ${settingsOverflow}`);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_7_settings.png`), fullPage: false });

    // 8. Test SOS Modal trigger
    // Click floating SOS button
    const sosBtn = page.getByRole('button', { name: /emergency|need help now|sos/i }).first();
    if (await sosBtn.isVisible()) {
      await sosBtn.click();
      await page.waitForTimeout(1000);
      const sosOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
      console.log(`[${vp.name}] SOS Modal: Overflow: ${sosOverflow}`);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_8_sos_modal.png`), fullPage: false });
      
      // Close SOS modal (Escape or close button)
      await page.keyboard.press('Escape');
      await page.waitForTimeout(500);
    }

    results.push({
      viewport: vp.name,
      width: vp.width,
      sidebarVisible,
      bottomNavVisible,
      expectedSidebar: vp.width >= 1024,
      expectedBottomNav: vp.width < 1024,
      overflow: {
        welcome: hasHorizontalOverflowWelcome,
        home: hasHorizontalOverflowHome,
        chat: chatOverflow,
        journal: journalOverflow,
        mood: moodOverflow,
        resources: resourcesOverflow,
        settings: settingsOverflow,
      }
    });

    await context.close();
  }

  // Multilingual check on desktop (1280) for Hindi and Kannada
  console.log('\n=== Testing Multilingual Layouts on Desktop (1280px) ===');
  const desktopContext = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const multiPage = await desktopContext.newPage();
  await multiPage.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' });
  const consent = multiPage.locator('input[type="checkbox"]').first();
  if (await consent.count() > 0) await consent.check();
  const guest = multiPage.getByRole('button', { name: /continue anonymously|start/i }).first();
  if (await guest.count() > 0) {
    await guest.click();
    await multiPage.waitForTimeout(2000);
  }

  // Switch to Hindi
  const hiBtn = multiPage.getByRole('button', { name: /हिन्दी/i }).first();
  if (await hiBtn.isVisible()) {
    await hiBtn.click();
    await multiPage.waitForTimeout(1000);
    await multiPage.screenshot({ path: path.join(SCREENSHOT_DIR, 'desktop_1280_home_hindi.png') });
    console.log('Hindi desktop screenshot saved.');
  }

  // Switch to Kannada
  const knBtn = multiPage.getByRole('button', { name: /ಕನ್ನಡ/i }).first();
  if (await knBtn.isVisible()) {
    await knBtn.click();
    await multiPage.waitForTimeout(1000);
    await multiPage.screenshot({ path: path.join(SCREENSHOT_DIR, 'desktop_1280_home_kannada.png') });
    console.log('Kannada desktop screenshot saved.');
  }

  await desktopContext.close();
  await browser.close();

  console.log('\n=== Summary Results ===');
  console.log(JSON.stringify(results, null, 2));

  // Assertions
  let allPassed = true;
  for (const r of results) {
    if (r.sidebarVisible !== r.expectedSidebar) {
      console.error(`FAILED: Sidebar visibility mismatch on ${r.viewport}: got ${r.sidebarVisible}, expected ${r.expectedSidebar}`);
      allPassed = false;
    }
    if (r.bottomNavVisible !== r.expectedBottomNav) {
      console.error(`FAILED: BottomNav visibility mismatch on ${r.viewport}: got ${r.bottomNavVisible}, expected ${r.expectedBottomNav}`);
      allPassed = false;
    }
    for (const [pageName, hasOverflow] of Object.entries(r.overflow)) {
      if (hasOverflow) {
        console.error(`FAILED: Horizontal overflow detected on ${r.viewport} on ${pageName}`);
        allPassed = false;
      }
    }
  }

  if (allPassed) {
    console.log('\n🎉 ALL RESPONSIVE TESTS & VIEWPORT CHECKS PASSED PERFECTLY!');
  } else {
    process.exitCode = 1;
  }
}

run().catch((err) => {
  console.error('Test execution failed:', err);
  process.exit(1);
});

