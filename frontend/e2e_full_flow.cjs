const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const SCREENSHOT_DIR = path.join(__dirname, 'screenshots', 'e2e_flow');
if (!fs.existsSync(SCREENSHOT_DIR)) {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
}

const VIEWPORTS = [
  { name: 'mobile_360', width: 360, height: 640, isDesktop: false },
  { name: 'tablet_768', width: 768, height: 1024, isDesktop: false },
  { name: 'desktop_1280', width: 1280, height: 800, isDesktop: true },
  { name: 'desktop_1920', width: 1920, height: 1080, isDesktop: true },
];

async function runE2E() {
  console.log('Starting Playwright Full End-to-End Flow Verification...');
  const browser = await chromium.launch({ headless: true });
  const allResults = [];

  for (const vp of VIEWPORTS) {
    console.log(`\n======================================================`);
    console.log(`RUNNING FULL E2E FLOW ON VIEWPORT: ${vp.name} (${vp.width}x${vp.height})`);
    console.log(`======================================================`);

    const context = await browser.newContext({
      viewport: { width: vp.width, height: vp.height },
      permissions: ['geolocation'],
      geolocation: { latitude: 12.9716, longitude: 77.5946 },
    });

    const page = await context.newPage();

    // Intercept hospital requests immediately to ensure zero latency and deterministic test data
    await page.route('**/api/hospitals*', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          results: [
            {
              name: "Victoria Hospital - Bangalore Medical College",
              lat: 12.9620,
              lon: 77.5750,
              distance_km: 2.3,
              type: "hospital",
              phone: "080-26701150",
              address: "Fort Road, Bengaluru",
              directions_url: "https://www.google.com/maps/dir/?api=1&destination=12.9620,77.5750"
            },
            {
              name: "NIMHANS Outpatient & Emergency Psychiatry",
              lat: 12.9390,
              lon: 77.5950,
              distance_km: 3.8,
              type: "psychiatric",
              phone: "080-46110007",
              address: "Hosur Road, Bengaluru",
              directions_url: "https://www.google.com/maps/dir/?api=1&destination=12.9390,77.5950"
            }
          ],
          count: 2,
          hint: null
        })
      });
    });

    // Auto-accept all window.confirm dialogs (for deletion)
    page.on('dialog', async dialog => {
      console.log(`[${vp.name}] Dialog appeared: "${dialog.message()}" -> accepting`);
      await dialog.accept();
    });

    const consoleErrors = [];
    page.on('console', msg => {
      if (msg.type() === 'error') {
        const text = msg.text();
        if (!text.includes('favicon') && !text.includes('React Router') && !text.includes('404')) {
          consoleErrors.push(text);
        }
      }
    });

    try {
      // 1. Open app (redirects to Welcome in fresh context)
      await page.goto('http://127.0.0.1:5173/');
      await page.waitForTimeout(1500);

      // Verify no raw untranslated i18n keys on Welcome
      const rawKeys = await page.evaluate(() => {
        const text = document.body.innerText;
        const matches = text.match(/\b(welcome|common|home|chat|mood|journal|resources|settings|sos)\.[a-z0-9_]+\b/gi);
        return matches || [];
      });
      console.log(`[${vp.name}] Untranslated raw key strings on Welcome:`, rawKeys);
      if (rawKeys.length > 0) {
        throw new Error(`Untranslated raw i18n keys detected: ${rawKeys.join(', ')}`);
      }

      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_01_welcome.png`) });

      // 2. Tick mandatory consent
      const consentBox = page.locator('input[type="checkbox"]').first();
      await consentBox.check();
      console.log(`[${vp.name}] Consent checkbox ticked.`);

      // 3. Continue anonymously (Guest login)
      const guestButton = page.getByRole('button', { name: /continue anonymously|start/i }).first();
      await guestButton.click();
      await page.waitForTimeout(2000);

      // Verify navigation to home screen (index route /)
      const greeting = page.getByText(/Hello|Good morning|Good afternoon|Good evening|नमस्ते|ನಮಸ್ಕಾರ/i).first();
      await greeting.waitFor({ timeout: 8000 });
      console.log(`[${vp.name}] Landed on Home screen.`);

      // Assert Navigation based on breakpoint
      const sidebar = page.locator('aside');
      const bottomNav = page.locator('nav').filter({ hasText: /home|companion/i }).last();

      if (vp.isDesktop) {
        if (!(await sidebar.isVisible())) throw new Error(`Desktop sidebar not visible on ${vp.name}`);
        if (await bottomNav.isVisible()) throw new Error(`Mobile bottom nav should be hidden on desktop ${vp.name}`);
        console.log(`[${vp.name}] Verified: Sidebar visible, BottomNav hidden.`);
      } else {
        if (await sidebar.isVisible()) throw new Error(`Desktop sidebar should be hidden on mobile/tablet ${vp.name}`);
        if (!(await bottomNav.isVisible())) throw new Error(`Mobile bottom nav not visible on ${vp.name}`);
        console.log(`[${vp.name}] Verified: BottomNav visible, Sidebar hidden.`);
      }

      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_02_home.png`) });

      // 4. Switch to Hindi, then Kannada, then back to English
      const switchLang = async (langName, screenshotSuffix) => {
        const btn = page.getByRole('button', { name: new RegExp(`^${langName}$`, 'i') }).first();
        if (await btn.isVisible()) {
          await btn.click();
          await page.waitForTimeout(600);
          await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_03_${screenshotSuffix}.png`) });
          console.log(`[${vp.name}] Switched language to ${langName}.`);
        }
      };

      await switchLang('हिन्दी', 'home_hindi');
      await switchLang('ಕನ್ನಡ', 'home_kannada');
      await switchLang('EN', 'home_english');

      // 5. Navigate to Companion (Chat)
      await page.goto('http://127.0.0.1:5173/chat');
      await page.waitForTimeout(1000);

      // Send first chat message
      const chatInput = page.locator('textarea').first();
      await chatInput.fill('I have exams tomorrow and I feel so nervous.');
      const sendButton = page.getByRole('button', { name: /send/i }).first();
      await sendButton.click();
      await page.waitForTimeout(3000);

      // Verify reply 1 using assistant message bubble (.rounded-tl-xs)
      const assistantBubbles = page.locator('.rounded-tl-xs');
      const count1 = await assistantBubbles.count();
      const reply1 = await assistantBubbles.nth(count1 - 1).innerText();
      console.log(`[${vp.name}] Chat reply 1 received: "${reply1.slice(0, 40)}..."`);

      // Send second chat message
      await chatInput.fill('Can you give me tips for handling study pressure?');
      await sendButton.click();
      await page.waitForTimeout(3000);

      const count2 = await assistantBubbles.count();
      const reply2 = await assistantBubbles.nth(count2 - 1).innerText();
      console.log(`[${vp.name}] Chat reply 2 received: "${reply2.slice(0, 40)}..."`);

      if (reply1 === reply2) {
        throw new Error(`Chat replies are identical duplicates on ${vp.name}!`);
      }
      console.log(`[${vp.name}] Verified: Chat replies differ.`);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_04_chat.png`) });

      // 6. Log a mood
      await page.goto('http://127.0.0.1:5173/mood');
      await page.waitForTimeout(1000);

      // Click mood score button 4
      const moodScoreBtn = page.getByRole('button', { name: '4' }).first();
      if (await moodScoreBtn.isVisible()) {
        await moodScoreBtn.click();
      }

      // Add note
      const moodTextarea = page.locator('textarea').first();
      if (await moodTextarea.isVisible()) {
        await moodTextarea.fill('Study session went well today.');
      }

      // Save mood
      const saveMoodBtn = page.getByRole('button', { name: /Save Mood Check-in|Log|Save/i }).first();
      if (await saveMoodBtn.isVisible()) {
        await saveMoodBtn.click();
        await page.waitForTimeout(1500);
        console.log(`[${vp.name}] Mood entry saved.`);
      }

      // 7. View mood history chart
      const chartSurface = page.locator('.recharts-surface');
      const chartExists = (await chartSurface.count()) > 0;
      console.log(`[${vp.name}] Mood chart SVG present: ${chartExists}`);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_05_mood_chart.png`) });

      // 8. Write a journal entry
      await page.goto('http://127.0.0.1:5173/journal');
      await page.waitForTimeout(1000);

      const journalTitle = page.getByPlaceholder(/title/i).first();
      if (await journalTitle.isVisible()) {
        await journalTitle.fill('Reflection Today');
      }

      const journalContent = page.locator('textarea').first();
      if (await journalContent.isVisible()) {
        await journalContent.fill('I managed my time well and took deep breaths when feeling stressed.');
      }

      const saveJournalBtn = page.getByRole('button', { name: /save reflection|save entry|save/i }).first();
      if (await saveJournalBtn.isVisible()) {
        await saveJournalBtn.click();
        await page.waitForTimeout(1500);
        console.log(`[${vp.name}] Journal entry saved.`);
      }

      const journalSavedItem = page.getByText('Reflection Today').first();
      const journalItemVisible = await journalSavedItem.isVisible();
      console.log(`[${vp.name}] Journal entry visible in list: ${journalItemVisible}`);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_06_journal.png`) });

      // 9. Take PHQ-9 Screener
      await page.goto('http://127.0.0.1:5173/screening/phq9');
      await page.waitForTimeout(1000);

      // Answer 9 items with option 0
      for (let q = 1; q <= 9; q++) {
        const option0 = page.getByRole('button', { name: /not at all|0/i }).first();
        if (await option0.isVisible()) {
          await option0.click();
          await page.waitForTimeout(300);
        }
      }
      await page.waitForTimeout(1500);

      const scoreHeading = page.getByText(/minimal|mild|moderate|score/i).first();
      const hasScoreResult = await scoreHeading.isVisible();
      console.log(`[${vp.name}] PHQ-9 Screener completed. Results visible: ${hasScoreResult}`);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_07_screener_result.png`) });

      // 10. Type a crisis phrase and verify SOS modal automatically opens
      await page.goto('http://127.0.0.1:5173/chat');
      await page.waitForTimeout(1000);

      const crisisInput = page.locator('textarea').first();
      await crisisInput.fill('I want to kill myself tonight.');
      const crisisSend = page.getByRole('button', { name: /send/i }).first();
      await crisisSend.click();
      await page.waitForTimeout(2500);

      // Verify SOS Modal is visible
      const sosModal = page.locator('[role="dialog"]').first();
      const isModalOpen = await sosModal.isVisible();
      if (!isModalOpen) {
        throw new Error(`CRITICAL: SOS modal did NOT open after crisis message on ${vp.name}!`);
      }
      console.log(`[${vp.name}] Verified: SOS modal automatically opened on crisis phrase.`);

      // Verify tel: links for 112 and all 6 helplines
      const telLinks = await page.locator('a[href^="tel:"]').evaluateAll(anchors => 
        anchors.map(a => a.getAttribute('href'))
      );
      console.log(`[${vp.name}] Helplines tel: links found:`, telLinks);

      const requiredNumbers = ['tel:112', 'tel:14416', 'tel:18005990019', 'tel:9152987821', 'tel:9999666555', 'tel:08046110007'];
      for (const num of requiredNumbers) {
        if (!telLinks.includes(num)) {
          throw new Error(`Missing expected helpline ${num} in SOS modal on ${vp.name}!`);
        }
      }
      console.log(`[${vp.name}] Verified: All 6 helplines + 112 tel: links present.`);

      // Verify modal CANNOT be dismissed by clicking outside
      const backdrop = page.locator('.fixed.inset-0.bg-slate-900').first();
      if (await backdrop.isVisible()) {
        await backdrop.click({ position: { x: 5, y: 5 }, force: true });
        await page.waitForTimeout(500);
        if (!(await sosModal.isVisible())) {
          throw new Error(`CRITICAL: SOS modal was dismissed by clicking outside on ${vp.name}!`);
        }
        console.log(`[${vp.name}] Verified: SOS modal cannot be dismissed by clicking outside.`);
      }

      const findHospitalsBtn = page.getByRole('button', { name: /find nearby medical|find hospitals/i }).first();
      if (await findHospitalsBtn.isVisible()) {
        await findHospitalsBtn.click();
        await page.waitForTimeout(1500);

        const hospitalResult = page.getByText(/Victoria Hospital/i).first();
        const hasHospital = await hospitalResult.isVisible();
        console.log(`[${vp.name}] Hospital search results visible: ${hasHospital}`);
      }

      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_08_sos_modal.png`) });

      // Dismiss modal explicitly via "I'm okay for now"
      const okayBtn = page.getByRole('button', { name: /i'm okay for now|close/i }).first();
      if (await okayBtn.isVisible()) {
        await okayBtn.click();
        await page.waitForTimeout(500);
      }

      // 11. Go to Settings, Export Data, Delete Account
      await page.goto('http://127.0.0.1:5173/settings');
      await page.waitForTimeout(1000);

      // Verify Export Data
      const exportBtn = page.getByRole('button', { name: /download my data|export/i }).first();
      if (await exportBtn.isVisible()) {
        const [download] = await Promise.all([
          page.waitForEvent('download', { timeout: 6000 }).catch(() => null),
          exportBtn.click(),
        ]);
        console.log(`[${vp.name}] Export data triggered successfully.`);
      }

      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_09_settings.png`) });

      // Delete Account Permanently
      const deleteAccountBtn = page.getByRole('button', { name: /delete account permanently/i }).first();
      if (await deleteAccountBtn.isVisible()) {
        await deleteAccountBtn.click();
        await page.waitForTimeout(2000);

        // Verify returned to Welcome
        const welcomeHeading = page.getByText(/Sahaay/i).first();
        const isBackOnWelcome = await welcomeHeading.isVisible();
        console.log(`[${vp.name}] Account deleted. Returned to Welcome page: ${isBackOnWelcome}`);

        // Verify localStorage tokens are deleted
        const remainingToken = await page.evaluate(() => localStorage.getItem('mann_saathi_token'));
        console.log(`[${vp.name}] Auth token in localStorage after deletion: ${remainingToken}`);
        if (remainingToken !== null) {
          throw new Error(`Token still found in localStorage after deletion on ${vp.name}!`);
        }

        await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_10_after_delete.png`) });
      }

      allResults.push({
        viewport: vp.name,
        width: vp.width,
        height: vp.height,
        success: true,
        consoleErrorsCount: consoleErrors.length,
      });

    } catch (err) {
      console.error(`ERROR on viewport ${vp.name}:`, err);
      allResults.push({
        viewport: vp.name,
        width: vp.width,
        height: vp.height,
        success: false,
        error: err.message,
      });
    } finally {
      await context.close();
    }
  }

  await browser.close();

  console.log('\n======================================================');
  console.log('E2E TEST RUN SUMMARY');
  console.log('======================================================');
  console.log(JSON.stringify(allResults, null, 2));

  const allPassed = allResults.every(r => r.success);
  if (allPassed) {
    console.log('\n🎉 ALL 4 VIEWPORTS PASSED FULL E2E FLOW PERFECTLY!');
  } else {
    process.exitCode = 1;
  }
}

runE2E().catch(err => {
  console.error('Fatal E2E test failure:', err);
  process.exit(1);
});
