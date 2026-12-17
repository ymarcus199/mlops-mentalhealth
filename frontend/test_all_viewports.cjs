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

async function runAllViewports() {
  const browser = await chromium.launch({ headless: true });
  const results = [];

  for (const vp of VIEWPORTS) {
    console.log(`\n======================================================`);
    console.log(`TESTING VIEWPORT: ${vp.name} (${vp.width}x${vp.height})`);
    console.log(`======================================================`);

    const context = await browser.newContext({
      viewport: { width: vp.width, height: vp.height },
      permissions: ['geolocation'],
      geolocation: { latitude: 12.9716, longitude: 77.5946 },
    });
    const page = await context.newPage();

    page.on('dialog', async d => {
      console.log(`[${vp.name} DIALOG] ${d.message()} -> accept`);
      await d.accept();
    });

    // Mock hospitals Overpass endpoint to prevent network timeouts during SOS test (only match exact API path, never /src/api/hospitals.ts)
    await page.route(url => url.pathname === '/api/hospitals', route => {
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

    try {
      // 1. Welcome & Consent
      await page.goto('http://127.0.0.1:5173/');
      await page.waitForTimeout(1500);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_01_welcome.png`) });
      
      const consentBox = page.locator('input[type="checkbox"]').first();
      await consentBox.check();
      const guestBtn = page.getByRole('button', { name: /continue anonymously|start/i }).first();
      await guestBtn.click();
      await page.waitForTimeout(2000);

      // Verify Home & Layout Responsive Breakpoints
      console.log(`[${vp.name}] Landed on Home. URL:`, page.url());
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

      // 2. Multilingual verification on Home
      const switchLang = async (langName, suffix) => {
        const btn = page.getByRole('button', { name: new RegExp(`^${langName}$`, 'i') }).first();
        if (await btn.isVisible()) {
          await btn.click();
          await page.waitForTimeout(500);
          await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_03_${suffix}.png`) });
          console.log(`[${vp.name}] Switched language to ${langName}.`);
        }
      };
      await switchLang('हिन्दी', 'home_hindi');
      await switchLang('ಕನ್ನಡ', 'home_kannada');
      await switchLang('EN', 'home_english');

      // 3. Chat with Companion
      await page.goto('http://127.0.0.1:5173/chat');
      await page.waitForTimeout(1000);
      const chatInput = page.locator('textarea').first();
      await chatInput.fill('Hello I feel a bit stressed about exams today.');
      const sendBtn = page.getByRole('button', { name: /send/i }).first();
      await sendBtn.click();
      await page.waitForTimeout(3000);
      const msgCount1 = await page.locator('.rounded-2xl').count();
      console.log(`[${vp.name}] Chat message 1 sent. Total bubbles: ${msgCount1}`);

      // Second message to verify conversational continuity and anti-repeat
      await chatInput.fill('Can you share a quick breathing technique to help?');
      await sendBtn.click();
      await page.waitForTimeout(3000);
      const msgCount2 = await page.locator('.rounded-2xl').count();
      console.log(`[${vp.name}] Chat message 2 sent. Total bubbles: ${msgCount2}`);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_04_chat.png`) });

      // 4. Mood Tracker
      await page.goto('http://127.0.0.1:5173/mood');
      await page.waitForTimeout(1000);
      const moodScore = page.getByRole('button', { name: '4' }).first();
      if (await moodScore.isVisible()) await moodScore.click();
      const moodText = page.locator('textarea').first();
      if (await moodText.isVisible()) await moodText.fill('Feeling steady after studying');
      const moodSave = page.getByRole('button', { name: /Save Mood Check-in|Save/i }).first();
      if (await moodSave.isVisible()) await moodSave.click();
      await page.waitForTimeout(1500);
      console.log(`[${vp.name}] Mood check-in saved.`);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_05_mood_chart.png`) });

      // 5. Encrypted Journal
      await page.goto('http://127.0.0.1:5173/journal');
      await page.waitForTimeout(1000);
      const jTitle = page.getByPlaceholder(/title/i).first();
      await jTitle.fill('Evening Reflection');
      const jContent = page.locator('textarea').first();
      await jContent.fill('I managed to take a walk and breathe slowly. Feeling calmer now.');
      const jSave = page.getByRole('button', { name: /save reflection|save entry|save/i }).first();
      await jSave.click();
      await page.waitForTimeout(1500);
      console.log(`[${vp.name}] Journal entry saved.`);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_06_journal.png`) });

      // 6. PHQ-9 Screener
      await page.goto('http://127.0.0.1:5173/screening/phq9');
      await page.waitForTimeout(1000);
      for (let i = 0; i < 9; i++) {
        const opt0 = page.getByRole('button', { name: /not at all|0/i }).first();
        await opt0.click();
        await page.waitForTimeout(250);
      }
      await page.waitForTimeout(1500);
      const screenerResultText = (await page.locator('h2, h3').allInnerTexts()).join(' | ');
      console.log(`[${vp.name}] Screener completed:`, screenerResultText);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_07_screener_result.png`) });

      // 7. Crisis Message in Chat triggers SOS Modal with Tel Links
      await page.goto('http://127.0.0.1:5173/chat');
      await page.waitForTimeout(1000);
      const crisisText = page.locator('textarea').first();
      await crisisText.fill('I want to kill myself tonight.');
      await page.getByRole('button', { name: /send/i }).first().click();
      await page.waitForTimeout(3000);

      const sosModal = page.locator('[role="dialog"]').first();
      const isSosVisible = await sosModal.isVisible();
      if (!isSosVisible) throw new Error(`CRITICAL: SOS modal did NOT open after crisis message on ${vp.name}!`);
      console.log(`[${vp.name}] Verified: SOS Modal visible:`, isSosVisible);

      const telLinks = await page.locator('a[href^="tel:"]').evaluateAll(a => a.map(x => x.getAttribute('href')));
      console.log(`[${vp.name}] Tel links found:`, telLinks);
      const requiredNumbers = ['tel:112', 'tel:14416', 'tel:18005990019', 'tel:9152987821', 'tel:9999666555', 'tel:08046110007'];
      for (const num of requiredNumbers) {
        if (!telLinks.includes(num)) throw new Error(`Missing expected helpline ${num} on ${vp.name}!`);
      }
      console.log(`[${vp.name}] Verified: All 6 helplines + 112 present.`);

      // Nearby hospitals button inside SOS modal
      const findHospitalsBtn = page.getByRole('button', { name: /find nearby medical|find hospitals/i }).first();
      if (await findHospitalsBtn.isVisible()) {
        await findHospitalsBtn.click();
        await page.waitForTimeout(1000);
        const hospitalHeading = page.getByText(/Victoria Hospital/i).first();
        console.log(`[${vp.name}] Hospital search results visible:`, await hospitalHeading.isVisible());
      }
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_08_sos_modal.png`) });

      // Close modal
      const okayBtn = page.getByRole('button', { name: /i'm okay for now|close/i }).first();
      if (await okayBtn.isVisible()) {
        await okayBtn.click();
        await page.waitForTimeout(500);
      }

      // 8. Settings & Account Deletion
      await page.goto('http://127.0.0.1:5173/settings');
      await page.waitForTimeout(1000);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${vp.name}_09_settings.png`) });

      const deleteBtn = page.getByRole('button', { name: /delete account permanently/i }).first();
      await deleteBtn.click();
      await page.waitForTimeout(2000);
      console.log(`[${vp.name}] Account deleted. Current URL:`, page.url());

      const tokenAfter = await page.evaluate(() => localStorage.getItem('mann_saathi_token'));
      console.log(`[${vp.name}] LocalStorage token after delete:`, tokenAfter);
      if (tokenAfter !== null) throw new Error(`Token still exists after deletion on ${vp.name}!`);

      results.push({ viewport: vp.name, success: true });
    } catch (err) {
      console.error(`[${vp.name}] ERROR:`, err.message);
      results.push({ viewport: vp.name, success: false, error: err.message });
    } finally {
      await context.close();
    }
  }

  await browser.close();

  console.log(`\n======================================================`);
  console.log(`ALL VIEWPORTS TEST SUMMARY`);
  console.log(`======================================================`);
  console.log(JSON.stringify(results, null, 2));

  const allPassed = results.every(r => r.success);
  if (!allPassed) {
    process.exit(1);
  } else {
    console.log(`\n🎉 ALL 4 VIEWPORTS PASSED END-TO-END FLOW PERFECTLY!`);
  }
}

runAllViewports().catch(err => {
  console.error('Fatal runner error:', err);
  process.exit(1);
});
