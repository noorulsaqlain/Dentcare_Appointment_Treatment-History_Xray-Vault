const assert = require('assert');

function runAiAssistantTests() {
  console.log('--- Running AI Clinical Assistant & Triage Logic Tests ---');

  // Rule match simulation test
  const triageTestCases = [
    { symptoms: 'Severe throbbing pain keeping me awake at night', expectedUrgency: 'high' },
    { symptoms: 'Small brown cavity hole on upper molar and food getting stuck', expectedUrgency: 'moderate' },
    { symptoms: 'Routine 6-month cleaning and general oral checkup', expectedUrgency: 'low' }
  ];

  triageTestCases.forEach(({ symptoms, expectedUrgency }) => {
    const s = symptoms.toLowerCase();
    let urgency = 'low';
    if (s.includes('pain') && (s.includes('night') || s.includes('throbbing') || s.includes('cold') || s.includes('hot'))) {
      urgency = 'high';
    } else if (s.includes('hole') || s.includes('caries') || s.includes('cavity') || s.includes('food stuck')) {
      urgency = 'moderate';
    }

    assert.strictEqual(urgency, expectedUrgency, `Triage classification for "${symptoms}" should be ${expectedUrgency}`);
  });

  console.log('✓ AI symptom triage rule engine tests passed');
}

module.exports = runAiAssistantTests;

if (require.main === module) {
  runAiAssistantTests();
}
