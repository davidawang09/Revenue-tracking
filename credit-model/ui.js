(function () {
  'use strict';
  var E = window.CreditEngine;
  var NS = 'http://www.w3.org/2000/svg';
  var $ = function (s, el) { return (el || document).querySelector(s); };

  // ---------- tiny DOM helpers ----------
  function h(tag, a) {
    var el = document.createElement(tag);
    a = a || {};
    for (var k in a) {
      if (k === 'text') el.textContent = a[k];
      else if (k === 'cls') el.className = a[k];
      else if (k === 'style') el.setAttribute('style', a[k]);
      else if (k.indexOf('on') === 0) el.addEventListener(k.slice(2), a[k]);
      else el.setAttribute(k, a[k]);
    }
    for (var i = 2; i < arguments.length; i++) {
      var c = arguments[i];
      if (c == null || c === false) continue;
      if (Array.isArray(c)) c.forEach(function (x) { if (x != null) el.append(x); });
      else el.append(c);
    }
    return el;
  }
  function sv(tag, a) {
    var el = document.createElementNS(NS, tag);
    a = a || {};
    for (var k in a) { if (k === 'text') el.textContent = a[k]; else el.setAttribute(k, a[k]); }
    return el;
  }
  function clear(el) { while (el.firstChild) el.removeChild(el.firstChild); return el; }

  // ---------- formatting ----------
  function B(x) {
    if (x == null || isNaN(x)) return '–';
    var a = Math.abs(x), s = x < 0 ? '−' : '';
    if (a < 0.05) return '$0';
    if (a >= 1000) return s + '$' + (a / 1000).toFixed(2) + 'tn';
    if (a < 9.95) return s + '$' + a.toFixed(1) + 'bn';
    return s + '$' + Math.round(a) + 'bn';
  }
  function BP(x) { return Math.round(x) + 'bp'; }
  function X(x) { return x.toFixed(1) + 'x'; }
  function P(x) { return Math.round(x * 100) + '%'; }
  function sgn(x, f) { return (x > 0 ? '+' : x < 0 ? '−' : '±') + f(Math.abs(x)); }
  function col(I) { return 'var(--s' + I.slot + ')'; }
  function sum(a) { return a.reduce(function (s, x) { return s + x; }, 0); }

  var ISS = E.ISSUERS;
  var YEARS = E.YEARS;
  var HY = E.HY_START;
  var R = E.RATINGS;

  // ---------- static content ----------
  var TAPE = [
    { k: 'ORCL 5y CDS', v: '295–315bp', s: 'Record · Oct 19', c: 'alert' },
    { k: 'SPCX 5y CDS', v: '~203bp', s: 'Record · mid-Oct', c: 'warn' },
    { k: 'AVGO 5y CDS', v: '122bp', s: 'Record · Aug', c: 'warn' },
    { k: 'META 5y CDS', v: '95bp', s: 'Record · Aug' },
    { k: 'CRWV 5y CDS', v: '>1,140bp', s: 'Distressed · Oct 15', c: 'alert' },
    { k: 'US IG OAS', v: '86bp', s: 'ICE BofA · Oct 1' },
    { k: 'Global IG OAS', v: '129bp', s: 'Widest since May-25 · Oct 23', c: 'warn' },
    { k: 'AI bond supply 2026', v: '~$220bn', s: '5 cos to Aug 10 · ~$250bn YE est.' },
    { k: 'OpenAI run-rate', v: '~$50bn', s: 'vs ~$68bn circulated · Oct 8', c: 'warn' }
  ];

  var CONTROLS = [
    { group: 'Credit market', items: [
      { id: 'igPeak', label: 'US IG OAS, 2027 peak', min: 70, max: 350, step: 5, fmt: function (v) { return v + 'bp'; }, help: 'Today ~95bp (est.). March 2020 peak was 373bp.' },
      { id: 'persist', label: 'Persistence into 2028–29', min: 0, max: 1, step: 0.05, fmt: P, help: '0% snaps back to 100bp, 100% stays at the peak.' },
      { id: 'aiPrem', label: 'AI risk premium vs today', min: 0, max: 2.5, step: 0.05, fmt: P, help: 'Scales each issuer’s spread above its rating curve. Oracle’s is ~140bp today.' },
      { id: 'ust', label: '5y Treasury yield', min: 2.5, max: 5.5, step: 0.1, fmt: function (v) { return v.toFixed(1) + '%'; } }
    ] },
    { group: 'AI demand', items: [
      { id: 'aiMon', label: 'AI monetization vs plan', min: 0.6, max: 1.2, step: 0.05, fmt: P, help: 'AI-linked revenue relative to what the capex plans assume.' },
      { id: 'honor', label: 'OpenAI commitments honored', min: 0.3, max: 1, step: 0.05, fmt: P, help: 'Hits Oracle most, then Microsoft, Amazon and Broadcom.' },
      { id: 'capexMult', label: 'Capex ambition vs plan', min: 0.7, max: 1.3, step: 0.05, fmt: P },
      { id: 'chipDecline', label: 'GPU/XPU residual value decline', min: 0, max: 0.7, step: 0.05, fmt: P, help: 'Raises the weight agencies put on SPVs and Broadcom’s guarantees.' },
      { id: 'eqDD', label: 'AI equity drawdown', min: -0.2, max: 0.6, step: 0.05, fmt: function (v) { return v < 0 ? '+' + Math.round(-v * 100) + '% rally' : '−' + Math.round(v * 100) + '%'; }, help: 'Scaled by each stock’s beta. Shrinks equity issuance capacity.' }
    ] },
    { group: 'Issuer & agency behavior', items: [
      { id: 'tol', label: 'Management spread tolerance', min: 0.5, max: 2, step: 0.1, fmt: function (v) { return v.toFixed(1) + '×'; }, help: 'Below 1× reacts earlier, above 1× keeps spending longer.' },
      { id: 'oaiTol', label: 'S&P cuts Oracle if OpenAI pays below', min: 0.5, max: 0.9, step: 0.05, fmt: P },
      { id: 'xpv', label: 'Broadcom XPV follow-on financing', min: 0, max: 100, step: 5, fmt: function (v) { return '$' + v + 'bn'; }, help: 'Broadcom guarantees ~50% of the senior debt.' },
      { id: 'avgoMA', label: 'Broadcom debt-funded M&A in 2028', min: 0, max: 80, step: 5, fmt: function (v) { return '$' + v + 'bn'; } }
    ] }
  ];

  var LEVER_SHORT = {
    'Capex cut (demand)': 'Capex cut: demand',
    'Capex cut (cost of capital)': 'Capex cut: spreads',
    'Capex cut (rating defense)': 'Capex cut: rating',
    'Capex cut (FCF-path defense)': 'Capex cut: FCF test',
    'Forced capex cut (market access)': 'Capex cut: access',
    'Buyback cut': 'Buybacks cut',
    'Dividend cut': 'Dividend cut',
    'Shift to SPV / leases': 'SPV / leases',
    'Equity issuance': 'Equity',
    'Equity (rating defense)': 'Equity: rating',
    'Liquidity drawdown': 'Cash drawdown',
    'RVG cash call to SPV lenders': 'Guarantee cash call',
    'Debt-funded M&A': 'M&A'
  };
  var LEVEL_NAME = ['Business as usual', 'Defensive', 'Retrench', 'Crisis'];

  var PLAYBOOK = {
    ORCL: 'Equity first (ATM, mandatory converts; $20bn ATM done in Q1 FY27), then customer-funded capex (prepayments, bring-your-own-chips), partner-financed data centers and leases, then capex deferral. Dividend cut is the last resort.',
    AVGO: 'Buybacks first. Then the size of new XPV guarantees. Equity only to defend the A- after a deal. Debt-funded M&A is the event risk: the playbook is to lever up at the bottom and de-lever (VMware, $69bn).',
    SPCX: 'Equity first: a ~$2tn market cap is the cheapest capital. Then GPU lease SPVs (Valor) and Starlink cash. Capex cuts come last under founder control.',
    META: 'Buybacks first, then off-balance-sheet joint ventures (Hyperion $27bn, El Paso $12.5bn), then capex trims. Low willingness to issue equity.',
    AMZN: 'No buyback to cut. Liquidity and leases first (pledged no more 2026 debt), then capex pacing. Equity only in extremis.',
    GOOGL: 'Equity is already in the mix ($80–85bn raise incl. $10bn Berkshire and a $40bn ATM). Then buybacks, multi-currency debt (century bond), then capex pacing.',
    MSFT: 'Leases and neocloud contracts carry the build (~$33bn neocloud deals, $329bn of data-center leases not yet commenced). Buybacks next, capex pacing last. Has not needed the bond market.'
  };

  var FACTS = {
    ORCL: [
      ['Market cap', '~$396bn ($130.66, Oct 19)', 'F'],
      ['Ratings', 'S&P BBB- stable (cut Jul 9, 2026) · Moody’s Baa2 negative', 'F'],
      ['5y CDS', '295–315bp, record (Oct 19)', 'F'],
      ['Debt', '$118bn long-term debt + $39bn leases (FactSet, Oct)', 'F'],
      ['Debt, YE-26E', '$135bn + $39bn leases', 'E'],
      ['Leases not yet commenced', '~$250bn, ~$125bn commencing 2027–29', 'E'],
      ['RPO', '$664bn (Q1 FY27), roughly half OpenAI', 'F'],
      ['FY27 capex guide', '$90–95bn; revenue ≥$90bn', 'F'],
      ['Q1 FY27', 'OCF $23bn, capex $28.5bn ($18bn net of prepayments), FCF −$5.4bn', 'F'],
      ['Cash burn', 'FY26 FCF −$23.7bn; S&P sees FY27 FOCF ~−$42bn', 'F'],
      ['S&P triggers', 'Leverage >4.5x sustained, or no credible path to positive FOCF by FY29', 'F']
    ],
    AVGO: [
      ['Market cap', '~$1.65tn (Oct)', 'F'],
      ['Ratings', 'Moody’s A3 · S&P A- positive (Jan-26) · Fitch BBB+', 'F'],
      ['5y CDS', 'Record 122bp (Aug); ~135bp now', 'E'],
      ['Debt', '$61.1bn principal (Aug 2, 2026), down from $67.1bn', 'F'],
      ['Q3 FY26', 'Revenue $29.6bn (+86%), AI $16.7bn (+221%), FCF $13.7bn', 'F'],
      ['Guide', 'Q4 revenue $34.8bn, AI $21.7bn; FY26 AI $58bn', 'F'],
      ['AI outline', '$115bn FY27, $230bn FY28 (model base haircuts to $105bn / $165bn)', 'F'],
      ['Guarantees', 'Residual value support on $30bn A1/A2 notes of the $35bn Anthropic chip SPV (Apollo, Blackstone; Jun-26)', 'F'],
      ['Follow-on', 'Talks for $60–100bn with a partial guarantee on a $60–70bn senior tranche (reported, not final)', 'F']
    ],
    SPCX: [
      ['Listing', 'Nasdaq, Jun 12, 2026 at $135; ~$75bn raised', 'F'],
      ['Market cap', '~$1.97tn (Oct)', 'F'],
      ['Ratings', 'Moody’s Baa1 · S&P BBB · Fitch BBB+ (Jun 18, stable)', 'F'],
      ['Bonds', '$25bn senior unsecured (Jun 23), 2031–2056; 2036s at T+140', 'F'],
      ['5y CDS', '~203bp, record (mid-Oct)', 'F'],
      ['Q3-26', 'Revenue $14.6bn (+161%), adj. EBITDA $8.8bn, net income $4.4bn', 'F'],
      ['Capex', 'Q3 $19.6bn ($16.4bn AI); 9M $48.1bn; Q4 guide $35–40bn', 'F'],
      ['Cash flow', '9M OCF $13.1bn; 9M FCF ~−$35bn', 'F'],
      ['Balance sheet', 'Cash $89.9bn; debt + finance leases $38.8bn (Q3)', 'F'],
      ['Off balance sheet', 'Valor GPU leases >$20bn; Colossus 1 leased to Anthropic at $1.25bn/month', 'F'],
      ['Guide', 'Q1-27 revenue $33–37bn', 'F']
    ]
  };

  var NOTES = {
    ORCL: {
      thesis: 'Oracle is the pressure valve in this system. It is the most levered builder, one notch above junk at S&P, and its CDS already sits in BB territory on our rating curve. In the model, Oracle’s rating turns on OpenAI’s ability to pay and on the FY29 cash-flow test, not on where spreads go. Oracle can cut GPU capex quickly. It cannot cut the ~$125bn of data-center leases that commence over 2027–29.',
      debates: [
        ['Can capex flex?', 'Consensus treats Oracle as locked into $90bn+ a year. GPU capex is contract-linked and flexible: Q1 cash capex was $18bn of $28.5bn after prepayments. Leases are not flexible, so adjusted leverage rises through commencements even as capex falls.', 'I'],
        ['Does it stay investment grade?', 'Base case: yes, by a thin margin. 2028E FCF lands near −$3bn against S&P’s path-to-positive test. Every run where OpenAI pays below the slider threshold ends as a fallen angel.', 'M'],
        ['What a downgrade does', 'About $117bn of Oracle bonds sit in the Bloomberg US Corporate index. A cut to BB+ would be the largest fallen angel on record and roughly 8% of a ~$1.4tn US high-yield market (est.). IG-only holders become forced sellers, and high yield cannot absorb $20–30bn a year of new Oracle paper. The downgrade itself shuts the debt window and forces the capex cut.', 'I']
      ],
      watch: [
        'Q2 FY27 results (mid-Dec): cash capex net of prepayments, lease commencements, RPO conversion.',
        'OpenAI funding: run-rate revenue (~$50bn vs a $70bn+ year-end target) and any renegotiation of the ~$300bn contract.',
        'Agency language: S&P’s “credible path to positive FOCF by FY2029” and resolution of Moody’s negative outlook.',
        '5y CDS above ~350bp: the market fully pricing BB.'
      ]
    },
    AVGO: {
      thesis: 'Broadcom has the strongest operating credit in the group: roughly $50bn of FCF this fiscal year heading toward $100bn, little capex, and falling debt. Its CDS hit a record because it is turning customer credit risk into its own contingent liability through XPU financing guarantees. The model weights those guarantees at 25%, rising as chip values fall. Broadcom stays single-A in every preset.',
      debates: [
        ['Is AVGO an AI-capex hedge?', 'Its AI revenue is a derivative of customers’ capex. The model gives it a 1.3× beta to delivered customer capex. In the air-pocket preset AI revenue falls about a quarter versus base, yet FCF stays strongly positive. The widening is premium, not default risk.', 'M'],
        ['How big can guarantees get?', '$30bn is supported today. A $60–100bn follow-on with a partial guarantee takes exposure to roughly $60–80bn. At a 55% chip-value decline the model’s cash call is $5–10bn a year, under one quarter of FCF.', 'M'],
        ['Event risk', 'Hock Tan’s playbook is debt-funded M&A when targets are cheap (CA, Symantec, VMware at $69bn). A downturn is exactly when Broadcom levers up. Use the M&A slider to see the rating headroom.', 'I']
      ],
      watch: [
        'Q4 FY26 (early Dec): the FY27 AI guide against the $115bn outline.',
        'XPV follow-on terms: guaranteed share, ratings, lender mix.',
        'Google TPU external sales (Anthropic, Meta) as a driver of Broadcom volume.',
        'CDS moves without estimate cuts are technical. Fade them.'
      ]
    },
    SPCX: {
      thesis: 'Starlink is the investment-grade anchor funding an AI build of about $16bn a quarter. SpaceX carries IG ratings, but its bonds and CDS trade like BB. The reasons are governance (founder voting control), a short public record, and AI revenue concentrated in short-term GPU rentals and one large lessee. Its cheapest capital is equity at a ~$2tn market cap, and the model has it reach for equity before debt.',
      debates: [
        ['Is the AI revenue durable?', 'The Q1-27 guide ($33–37bn) more than doubles revenue, much of it compute leasing (Anthropic at $1.25bn a month). If AI monetization runs 20%+ below plan, the model takes SpaceX down one notch on revenue quality.', 'E'],
        ['Funding mix', '9M FCF of −$35bn plus $35–40bn of Q4 capex leaves roughly $60bn of cash at year-end (est.). Base 2027E needs about $40bn of new debt, or equity instead if spreads widen.', 'M'],
        ['Whose reaction function?', 'Founder-controlled boards cut capex last. The model gives SpaceX high pain thresholds and an early equity lever. A joint equity drawdown and AI revenue miss removes both cushions at once.', 'I']
      ],
      watch: [
        'Q4 capex against the $35–40bn guide, and the first 2027 capex guide.',
        'The next bond deal’s concession against June’s T+140 print.',
        'Anthropic lease terms, and any second large lessee.',
        'Lock-up expiries and index flows, which set the equity lever’s capacity.'
      ]
    }
  };

  var SOURCES = [
    ['CNBC: Oracle debt faces an AI stress test (Oct 19, 2026)', 'https://www.cnbc.com/2026/10/19/oracle-debt-faces-an-ai-stress-test-why-some-investors-arent-worried-.html'],
    ['CNBC: Credit investors are not ready to move on from the AI rout (Oct 19, 2026)', 'https://www.cnbc.com/2026/10/19/coreweave-oracle-ai-credit-stress.html'],
    ['CNBC: CoreWeave CDS hit distress levels (Oct 15, 2026)', 'https://www.cnbc.com/2026/10/15/coreweave-credit-default-swaps-hit-distress-levels-as-investors-sour-on-ai-debt.html'],
    ['Securitas: Oracle CDS record 288bp', 'https://www.securitasglobal.com/risk-perspectives/oracle-cds-record-288-basis-points-ai-debt/'],
    ['The Next Web: S&P cuts Oracle to one notch above junk', 'https://thenextweb.com/news/oracle-sp-downgrade-ai-spending-junk-risk'],
    ['ERP Today: Oracle Q1 FY27, $664bn backlog', 'https://erp.today/oracle-q1-fy27-results-664b-backlog-ai-contracts/'],
    ['StreetInsider: Moody’s affirms Oracle Baa2, negative outlook', 'https://www.streetinsider.com/Corporate+News/Moodys+affirms+Oracle+rating+at+Baa2+with+negative+outlook/25927273.html'],
    ['Broadcom Q3 FY26 8-K', 'https://www.sec.gov/Archives/edgar/data/0001730168/000173016826000076/avgo-08022026x8kxex99.htm'],
    ['Broadcom Q3 FY26 10-Q', 'https://www.sec.gov/Archives/edgar/data/0001730168/000173016826000080/avgo-20260802.htm'],
    ['Seeking Alpha: Broadcom outlines $115bn FY27, $230bn FY28 AI revenue', 'https://seekingalpha.com/news/4639799-broadcom-forecasts-58b-fiscal-2026-ai-revenue-and-outlines-115b-in-2027-230b-in-2028'],
    ['Bloomberg: Broadcom credit risk soars on AI debt backstops (Aug 24, 2026)', 'https://www.bloomberg.com/news/articles/2026-08-24/broadcom-credit-risk-soars-on-mega-ai-debt-financing-backstops'],
    ['Investing.com: Apollo, Blackstone finalize $35bn chip financing for Anthropic', 'https://www.investing.com/news/company-news/apollo-blackstone-finalize-35-billion-ai-chip-financing-for-anthropic-4729436'],
    ['CNBC: SpaceX IPO, SPCX closes at $161', 'https://www.cnbc.com/2026/06/12/spacex-ipo-spcx-live-updates.html'],
    ['CNBC: SpaceX raises $25bn in debt after IPO (Jun 23, 2026)', 'https://www.cnbc.com/2026/06/23/spacex-debt-bond-market-ipo.html'],
    ['Yahoo Finance: SpaceX lands investment-grade ratings', 'https://uk.finance.yahoo.com/news/spacex-lands-investment-grade-credit-083755018.html'],
    ['CNBC: SpaceX Q3 2026 earnings', 'https://www.cnbc.com/2026/10/20/spacex-spcx-earnings-live-updates-q3-2026html.html'],
    ['Motley Fool: SpaceX Q3 cash, debt and capex', 'https://www.fool.com/investing/2026/10/23/not-starlink-not-starship-not-grok-561-million-of/'],
    ['Liquidity Finder: SpaceX Q4 capex guide', 'https://liquidityfinder.com/news/starlink-pays-the-bill-what-spacexs-third-quarter-says-about-who-funds-the-ai-buildout'],
    ['Meta Q2 2026 8-K', 'https://www.sec.gov/Archives/edgar/data/0001326801/000162828026050596/meta-06302026xexhibit991.htm'],
    ['r40: Meta Hyperion exposure $46.03bn', 'https://r40.io/news/meta-hyperion-46bn-bond-fell-less-than-2032-note/'],
    ['Alphabet Q2 2026 8-K', 'https://www.sec.gov/Archives/edgar/data/0001652044/000165204426000066/googexhibit991q22026.htm'],
    ['Bloomberg: Alphabet’s $80bn equity raise with $10bn Berkshire', 'https://www.bloomberg.com/news/articles/2026-06-01/alphabet-to-raise-80-billion-in-equity-capital-for-ai-spending'],
    ['Amazon Q2 2026 results', 'https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Second-Quarter-Results/'],
    ['Fortune: Amazon’s $25bn bond sale (Jul 8, 2026)', 'https://fortune.com/2026/07/08/amazons-25-billion-surprise-bond-sale-dangled-extra-yield-to-lure-in-buyers/'],
    ['Microsoft FY2026 10-K', 'https://www.sec.gov/Archives/edgar/data/0000789019/000119312526323660/msft-20260630.htm'],
    ['JPMorgan AM: Hyperscalers, now also a credit story', 'https://am.jpmorgan.com/lu/en/asset-management/adv/insights/market-insights/market-updates/on-the-minds-of-investors/hyperscaler-debt-issuance-ai-buildout/'],
    ['Sage Advisory: Hyperscaler debt deluge and IG spreads', 'https://www.sageadvisory.com/article/hyperscaler-debt-deluge-the-new-driver-of-ig-spread-pressure'],
    ['Quartz: Hyperscalers displacing banks as top US bond issuers', 'https://qz.com/tech-hyperscaler-bond-issuance-investment-grade-index-050526'],
    ['MarketScale: Credit spreads hit a 17-month high', 'https://www.marketscale.com/industries/business-services/credit-spreads-hit-a-17-month-high-as-the-ai-trade-loses-its-nerve'],
    ['CNBC: AI stocks sink on OpenAI revenue report (Oct 8, 2026)', 'https://www.cnbc.com/2026/10/08/open-ai-revenue-nvidia-oracle-coreweave.html']
  ];

  // ---------- state ----------
  var state = { preset: 'base', S: Object.assign({}, E.PRESETS.base), deep: 'ORCL' };
  var BASE = E.run(E.PRESETS.base);
  var AIRPOCKET = E.run(E.PRESETS.airpocket);

  // ---------- tooltip ----------
  var tip = $('#tip');
  function showTip(x, y, title, rows) {
    clear(tip);
    tip.append(h('div', { cls: 'tv-h', text: title }));
    rows.forEach(function (r) {
      var l = h('span', { cls: 'l' });
      if (r.color) l.append(h('i', { cls: 'lk', style: 'background:' + r.color }));
      l.append(document.createTextNode(r.label));
      tip.append(h('div', { cls: 'tv-r', style: r.strong ? 'font-weight:600' : '' }, l, h('span', { cls: 'n', text: r.value })));
    });
    tip.hidden = false;
    var w = tip.offsetWidth, ht = tip.offsetHeight;
    var left = x + 14, top = y + 14;
    if (left + w > window.innerWidth - 8) left = Math.max(8, x - w - 14);
    if (top + ht > window.innerHeight - 8) top = Math.max(8, y - ht - 14);
    tip.style.left = left + 'px'; tip.style.top = top + 'px';
  }
  function hideTip() { tip.hidden = true; }

  // ---------- scale helpers ----------
  function niceStep(raw) {
    if (raw <= 0) return 1;
    var p = Math.pow(10, Math.floor(Math.log10(raw))), n = raw / p;
    return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
  }
  function axisMax(v, n) { var st = niceStep(v / (n || 4)); return { max: Math.max(st, Math.ceil(v / st) * st), step: st }; }

  // ---------- tape ----------
  function renderTape() {
    var el = clear($('#tape'));
    TAPE.forEach(function (t) {
      el.append(h('div', { cls: 'tick' + (t.c ? ' ' + t.c : '') }, h('span', { cls: 'k', text: t.k }), h('span', { cls: 'v', text: t.v }), h('span', { cls: 's', text: t.s })));
    });
  }

  // ---------- controls ----------
  var inputs = {};
  function presetKeyFor(S) {
    for (var k in E.PRESETS) {
      var P0 = E.PRESETS[k], same = true;
      CONTROLS.forEach(function (g) { g.items.forEach(function (c) { if (Math.abs(P0[c.id] - S[c.id]) > 1e-9) same = false; }); });
      if (same) return k;
    }
    return 'custom';
  }
  function buildControls() {
    var c = clear($('#controls'));
    c.append(h('div', { cls: 'card-head' }, h('h2', { text: 'Scenario' })));
    var pre = h('div', { cls: 'presets', role: 'group', 'aria-label': 'Scenario presets' });
    Object.keys(E.PRESETS).forEach(function (k) {
      pre.append(h('button', { cls: 'preset', type: 'button', 'data-k': k, 'aria-pressed': 'false', onclick: function () { applyPreset(k); } },
        h('span', { cls: 'dot', 'aria-hidden': 'true' }), h('span', { text: E.PRESETS[k].label })));
    });
    c.append(pre);
    c.append(h('p', { cls: 'blurb', id: 'blurb' }));
    CONTROLS.forEach(function (g) {
      var gr = h('div', { cls: 'cgroup' }, h('h4', { text: g.group }));
      g.items.forEach(function (it) {
        var inp = h('input', { type: 'range', id: 'c-' + it.id, min: it.min, max: it.max, step: it.step });
        var out = h('output', { for: 'c-' + it.id, id: 'o-' + it.id });
        inp.addEventListener('input', function () { state.S[it.id] = parseFloat(inp.value); state.preset = presetKeyFor(state.S); syncControls(); schedule(); });
        inputs[it.id] = { inp: inp, out: out, it: it };
        gr.append(h('div', { cls: 'ctrl' }, h('div', { cls: 'row' }, h('label', { for: 'c-' + it.id, text: it.label }), out), inp, it.help ? h('p', { cls: 'help', text: it.help }) : null));
      });
      c.append(gr);
    });
    c.append(h('button', { cls: 'btn', type: 'button', onclick: function () { applyPreset(state.preset === 'custom' ? (state.lastPreset || 'base') : state.preset); } , text: 'Reset assumptions to preset' }));
  }
  function applyPreset(k) {
    state.preset = k; state.lastPreset = k;
    state.S = Object.assign({}, E.PRESETS[k]);
    syncControls(); render();
  }
  function syncControls() {
    var ref = E.PRESETS[state.preset === 'custom' ? (state.lastPreset || 'base') : state.preset];
    Object.keys(inputs).forEach(function (id) {
      var o = inputs[id];
      if (document.activeElement !== o.inp) o.inp.value = state.S[id];
      o.out.textContent = o.it.fmt(state.S[id]);
      o.out.classList.toggle('chg', Math.abs(ref[id] - state.S[id]) > 1e-9);
    });
    document.querySelectorAll('.preset').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-k') === state.preset)); });
    var blurb = $('#blurb');
    if (state.preset === 'custom') blurb.textContent = 'Custom scenario. Changed assumptions are highlighted against the ' + E.PRESETS[state.lastPreset || 'base'].short.toLowerCase() + ' preset.';
    else blurb.textContent = E.PRESETS[state.preset].blurb;
  }

  // ---------- derived metrics ----------
  function totals(r, id, key) { return sum(r.issuers[id].years.map(function (y) { return y[key] || 0; })); }
  function capexDelivered(r, ids) {
    var real = 0, plan = 0;
    (ids || ISS.map(function (I) { return I.id; })).forEach(function (id) {
      var I = E.byId(id); if (I.supplier) return;
      r.issuers[id].years.forEach(function (y, k) { real += y.capex; plan += I.capex[k]; });
    });
    return { real: real, plan: plan, ratio: real / plan };
  }
  function ratingMoves(r) {
    var out = [];
    ISS.forEach(function (I) {
      var ys = r.issuers[I.id].years, last = ys[ys.length - 1].rating;
      var worst = ys.reduce(function (w, y) { return R.indexOf(y.rating) > R.indexOf(w) ? y.rating : w; }, I.rating0);
      var d = R.indexOf(worst) - R.indexOf(I.rating0);
      var up = R.indexOf(last) < R.indexOf(I.rating0);
      var faYear = null;
      ys.forEach(function (y) { if (faYear == null && R.indexOf(y.rating) >= HY && R.indexOf(I.rating0) < HY) faYear = y.year; });
      if (d > 0 || up) out.push({ I: I, from: I.rating0, worst: worst, last: last, notches: d, up: up && d === 0, fa: faYear });
    });
    return out;
  }
  function leverSet(r, id) {
    var m = {};
    r.issuers[id].years.forEach(function (y) { y.log.forEach(function (l) { if (l.amt > 0.5) m[l.lever] = (m[l.lever] || 0) + l.amt; }); });
    return Object.keys(m).map(function (k) { return { lever: k, amt: m[k] }; }).sort(function (a, b) { return b.amt - a.amt; });
  }

  // ---------- summary ----------
  function renderSummary(r) {
    var S = state.S;
    $('#scen-name').textContent = state.preset === 'custom' ? 'Custom scenario' : E.PRESETS[state.preset].label;
    var tiles = clear($('#tiles'));
    var g27 = r.agg[0].gross, b27 = BASE.agg[0].gross;
    var all = sum(r.agg.map(function (a) { return a.gross + a.spv; }));
    var spvAll = sum(r.agg.map(function (a) { return a.spv; }));
    var cd = capexDelivered(r);
    var moves = ratingMoves(r);
    function tile(lab, val, sub, delta) {
      return h('div', { cls: 'tile' }, h('span', { cls: 'lab', text: lab }), h('span', { cls: 'val', text: val }), delta || null, h('span', { cls: 'sub', text: sub }));
    }
    var d27 = g27 - b27;
    tiles.append(tile('2027E AI corporate bond supply', B(g27), '2026E ~$240bn · Street ~$400bn for the five hyperscalers',
      state.preset === 'base' ? null : h('span', { cls: 'sub ' + (d27 > 0 ? 'delta-up' : 'delta-dn'), text: sgn(d27, B) + ' vs base' })));
    tiles.append(tile('AI debt 2027E–29E incl. SPVs', B(all), 'of which SPV and project debt ' + B(spvAll)));
    tiles.append(tile('Capex delivered vs plan, 2027E–29E', P(cd.ratio), B(Math.max(0, cd.plan - cd.real)) + ' of planned capex not spent'));
    var downs = moves.filter(function (m) { return m.notches > 0; });
    var fa = moves.filter(function (m) { return m.fa; });
    var mv = downs.length ? downs.length + ' downgraded' : 'No downgrades';
    var sub = downs.length ? downs.map(function (m) { return m.I.id + ' ' + m.from + ' to ' + m.worst; }).join(' · ') + (fa.length ? ' · fallen angel: ' + fa.map(function (m) { return m.I.id; }).join(', ') : '') : 'All seven issuers hold their ratings through 2029E';
    var ups = moves.filter(function (m) { return m.up; });
    if (ups.length) sub += ' · upgraded: ' + ups.map(function (m) { return m.I.id + ' to ' + m.last; }).join(', ');
    tiles.append(tile('Rating actions by 2029E', mv, sub));
    renderWhy(r);
  }

  function renderWhy(r) {
    var S = state.S;
    var ul = clear($('#why'));
    function li(tag, text) { ul.append(h('li', {}, h('span', { cls: 'tag', text: tag }), h('span', { text: text }))); }
    var a0 = r.agg[0];
    var five = ['ORCL', 'META', 'AMZN', 'GOOGL', 'MSFT'];
    var corp5 = sum(five.map(function (id) { return r.issuers[id].years[0].gross; }));
    var diff = a0.gross - BASE.agg[0].gross;
    var eq = sum(ISS.map(function (I) { return r.issuers[I.id].years[0].eq; }));
    var t = 'Corporate AI bond supply is ' + B(a0.gross) + ' in 2027E, about ' + P(a0.gross / 2000) + ' of a ~$2.0tn US investment-grade year, plus ' + B(a0.spv) + ' through SPVs and project debt. The five hyperscalers account for ' + B(corp5) + ' against a Street estimate near $400bn, because equity (' + B(eq) + ' in 2027E) and partner capital absorb part of the gap.';
    if (state.preset !== 'base' && Math.abs(diff) > 10) t += ' That is ' + B(Math.abs(diff)) + (diff < 0 ? ' below' : ' above') + ' the base case.';
    li('Supply', t);

    var ranked = ISS.map(function (I) { return { I: I, g: totals(r, I.id, 'gross') }; }).sort(function (a, b) { return b.g - a.g; });
    var who = ranked[0].I.name + ' (' + B(ranked[0].g) + ') and ' + ranked[1].I.name + ' (' + B(ranked[1].g) + ') are the largest borrowers over 2027E–29E.';
    if (totals(r, 'MSFT', 'gross') < 1) who += ' Microsoft funds itself from cash flow and leases and stays out of the bond market.';
    if (totals(r, 'AVGO', 'gross') < 1) who += ' Broadcom repays maturities from free cash flow.';
    li('Borrowers', who);

    var moves = ISS.map(function (I) { return { I: I, d: r.issuers[I.id].years[0].spread - I.spread0, s: r.issuers[I.id].years[0].spread }; }).sort(function (a, b) { return b.d - a.d; });
    var st = 'By end-2027E ' + moves[0].I.name + ' moves most, ' + sgn(moves[0].d, BP) + ' to ' + BP(moves[0].s) + ', followed by ' + moves[1].I.name + ' (' + sgn(moves[1].d, BP) + ').';
    if (a0.supplyPrem > 4) st += ' The supply overhang alone adds about ' + BP(a0.supplyPrem) + ' to every name.';
    var last = moves[moves.length - 1];
    if (last.d < -5) st += ' ' + last.I.name + ' tightens ' + BP(-last.d) + '.';
    li('Spreads', st);

    var cd = capexDelivered(r);
    var lev = {};
    ISS.forEach(function (I) { leverSet(r, I.id).forEach(function (x) { lev[x.lever] = (lev[x.lever] || 0) + x.amt; }); });
    var top = Object.keys(lev).map(function (k) { return { k: k, v: lev[k] }; }).sort(function (a, b) { return b.v - a.v; }).slice(0, 3);
    var rx = 'Issuers deliver ' + P(cd.ratio) + ' of planned 2027E–29E capex.';
    if (top.length) rx += ' The biggest levers are ' + top.map(function (x) { return LEVER_SHORT[x.k].toLowerCase() + ' (' + B(x.v) + ')'; }).join(', ') + '.';
    else rx += ' No issuer needs to pull a lever.';
    var zero = r.agg.filter(function (a) { return a.gross < 20; }).map(function (a) { return a.year + 'E'; });
    if (zero.length) rx += ' Corporate issuance all but stops in ' + zero.join(' and ') + ': the hyperscalers turn free-cash-flow positive once capex is cut, so widening is self-correcting for them.';
    li('Reaction', rx);

    var o = r.issuers.ORCL, oy = o.years, worst = oy.reduce(function (w, y) { return R.indexOf(y.rating) > R.indexOf(w.rating) ? y : w; }, oy[0]);
    var peak = Math.max.apply(null, oy.map(function (y) { return y.lev; }));
    var ot;
    if (R.indexOf(worst.rating) >= HY) {
      var why = [];
      if (worst.qualHit || oy.some(function (y) { return y.qualHit; })) why.push('OpenAI paying below ' + P(S.oaiTol) + ' of its commitments');
      if (oy.some(function (y) { return y.fcfHit; })) why.push('missing the FY29 cash-flow test');
      if (oy.some(function (y) { return y.down > 0; })) why.push('leverage above 4.5x');
      var fy = oy.filter(function (y) { return R.indexOf(y.rating) >= HY; })[0];
      ot = 'Oracle falls to ' + worst.rating + ' in ' + fy.year + 'E, triggered by ' + why.join(' and ') + '. About $117bn of index debt would move to high yield, the largest fallen angel on record. Its spread peaks at ' + BP(Math.max.apply(null, oy.map(function (y) { return y.spread; }))) + '.';
    } else {
      ot = 'Oracle holds ' + oy[2].rating + '. 2028E free cash flow is ' + B(oy[1].fcf) + ' against S&P’s path-to-positive test, and adjusted leverage peaks at ' + X(peak) + ' against the 4.5x trigger.';
      if (oy[1].fcf < 0) ot += ' The margin is thin. A few points less from OpenAI tips it.';
    }
    li('Oracle', ot);

    var a = r.issuers.AVGO, a1 = a.years[1], b1 = BASE.issuers.AVGO.years[1];
    var dAi = a1.aiRev - b1.aiRev;
    var at = 'Broadcom’s 2028E AI revenue is ' + B(a1.aiRev) + (Math.abs(dAi) < 1 ? ', in line with base, ' : ' (' + sgn(dAi, B) + ' vs base) ') + 'because its customers deliver ' + P(a1.capexIdx) + ' of planned spend. Guarantee exposure reaches ' + B(a1.rvg);
    var pay = sum(a.years.map(function (y) { return y.payout || 0; }));
    at += pay > 0.5 ? ', with ' + B(pay) + ' of cash calls.' : '.';
    at += ' Rating ' + a.years[2].rating + ', leverage ' + X(Math.max.apply(null, a.years.map(function (y) { return y.lev; }))) + ' at peak.';
    li('Broadcom', at);

    var sp = r.issuers.SPCX, s0 = sp.years[0];
    var stx = 'SpaceX funds a ' + B(s0.capex) + ' 2027E build with ' + B(s0.ocf) + ' of operating cash flow, ' + B(s0.gross) + ' of new debt' + (s0.eq > 0.5 ? ' and ' + B(s0.eq) + ' of equity.' : ' and no new equity.') + ' It ends 2029E at ' + sp.years[2].rating + ' with leverage peaking at ' + X(Math.max.apply(null, sp.years.map(function (y) { return y.lev; }))) + '.';
    if (sp.years.some(function (y) { return y.qualHit; })) stx += ' The one-notch cut comes from AI revenue quality, not leverage.';
    li('SpaceX', stx);
  }

  // ---------- supply chart ----------
  function supplyData(r) {
    var cats = ['2025A', '2026E', '2027E', '2028E', '2029E'];
    return cats.map(function (c, i) {
      var segs;
      if (i < 2) {
        var Hh = E.HISTORY[i === 0 ? 2025 : 2026];
        segs = ISS.map(function (I) { return { id: I.id, name: I.name, color: col(I), v: Hh[I.id] }; });
        segs.push({ id: 'SPV', name: 'SPV / project debt', color: 'var(--s8)', v: Hh.SPV });
      } else {
        var k = i - 2;
        segs = ISS.map(function (I) { return { id: I.id, name: I.name, color: col(I), v: r.issuers[I.id].years[k].gross }; });
        segs.push({ id: 'SPV', name: 'SPV / project debt', color: 'var(--s8)', v: r.agg[k].spv });
      }
      var base = i < 2 ? null : BASE.agg[i - 2].gross + BASE.agg[i - 2].spv;
      return { cat: c, segs: segs, total: sum(segs.map(function (s) { return s.v; })), base: base };
    });
  }
  function renderSupply(r) {
    var leg = clear($('#supply-legend'));
    ISS.forEach(function (I) { leg.append(h('span', {}, h('i', { cls: 'sw', style: 'background:' + col(I) }), I.name)); });
    leg.append(h('span', {}, h('i', { cls: 'sw', style: 'background:var(--s8)' }), 'SPV / project debt'));
    leg.append(h('span', {}, h('i', { cls: 'sw', style: 'background:transparent;border:1.5px solid var(--ink-2)' }), 'Base case total'));
    leg.append(h('span', {}, h('i', { cls: 'lk', style: 'background:var(--ink-2);height:1px' }), 'Street 2027E for the five hyperscalers, ~$400bn'));

    var data = supplyData(r);
    var el = clear($('#chart-supply'));
    var W = Math.max(320, el.clientWidth || 700), Ht = 300;
    var m = { t: 26, r: 10, b: 26, l: 46 };
    var maxV = Math.max(420, Math.max.apply(null, data.map(function (d) { return Math.max(d.total, d.base || 0); })));
    var ax = axisMax(maxV, 4);
    var iw = W - m.l - m.r, ih = Ht - m.t - m.b;
    var y = function (v) { return m.t + ih - (v / ax.max) * ih; };
    var band = iw / data.length;
    var bw = 24;
    var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + Ht, width: '100%', role: 'img', 'aria-label': 'Stacked columns of AI debt supply by issuer, 2025A to 2029E' });
    var g = sv('g', { class: 'grid' });
    for (var v = 0; v <= ax.max + 1e-9; v += ax.step) {
      g.append(sv('line', { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v) }));
      var tx = sv('text', { x: m.l - 8, y: y(v) + 4, 'text-anchor': 'end', class: 'lbl', text: '$' + v });
      g.append(tx);
    }
    svg.append(g);
    // Street reference over 2027E
    var x27 = m.l + band * 2.5;
    svg.append(sv('line', { x1: x27 - band * 0.42, x2: x27 + band * 0.42, y1: y(400), y2: y(400), style: 'stroke:var(--ink-2);stroke-width:1' }));

    data.forEach(function (d, i) {
      var cx = m.l + band * (i + 0.5);
      var x0 = cx - bw / 2 - (d.base != null ? 7 : 0);
      var acc = 0;
      var nonzero = d.segs.filter(function (s) { return s.v > 0.05; });
      nonzero.forEach(function (s, j) {
        var y0 = y(acc), y1 = y(acc + s.v);
        var hgt = Math.max(0, y0 - y1 - (j < nonzero.length - 1 ? 2 : 0));
        var top = j === nonzero.length - 1;
        var rr = top ? Math.min(4, hgt) : 0;
        var path;
        var yt = y1 + (j < nonzero.length - 1 ? 2 : 0);
        if (j < nonzero.length - 1) yt = y0 - hgt;
        if (rr > 0) path = 'M' + x0 + ',' + y0 + 'V' + (yt + rr) + 'Q' + x0 + ',' + yt + ' ' + (x0 + rr) + ',' + yt + 'H' + (x0 + bw - rr) + 'Q' + (x0 + bw) + ',' + yt + ' ' + (x0 + bw) + ',' + (yt + rr) + 'V' + y0 + 'Z';
        else path = 'M' + x0 + ',' + y0 + 'V' + yt + 'H' + (x0 + bw) + 'V' + y0 + 'Z';
        svg.append(sv('path', { d: path, class: 'seg', 'data-col': i, style: 'fill:' + s.color }));
        acc += s.v;
      });
      if (d.base != null) {
        var bx = cx + bw / 2 - 3;
        svg.append(sv('rect', { x: bx, y: y(d.base), width: 8, height: Math.max(0, y(0) - y(d.base)), rx: 2, style: 'fill:none;stroke:var(--ink-2);stroke-width:1.2' }));
      }
      svg.append(sv('text', { x: x0 + bw / 2, y: y(d.total) - 7, 'text-anchor': 'middle', class: 'lbl-ink', text: B(d.total) }));
      svg.append(sv('text', { x: cx, y: Ht - 8, 'text-anchor': 'middle', class: 'lbl', text: d.cat }));
      var hit = sv('rect', { x: m.l + band * i, y: m.t, width: band, height: ih, class: 'hit', tabindex: '0', 'aria-label': d.cat + ' total ' + B(d.total) });
      function tipFor(ev) {
        var rows = d.segs.slice().reverse().map(function (s) { return { label: s.name, value: B(s.v), color: s.color }; });
        rows.push({ label: 'Total', value: B(d.total), strong: true });
        if (d.base != null) rows.push({ label: 'Base case total', value: B(d.base) });
        var bb = hit.getBoundingClientRect();
        showTip(ev && ev.clientX != null ? ev.clientX : bb.left + bb.width / 2, ev && ev.clientY != null ? ev.clientY : bb.top + 20, d.cat + (i < 2 ? ' (reported / est.)' : ' (model)'), rows);
      }
      hit.addEventListener('pointermove', tipFor);
      hit.addEventListener('pointerleave', hideTip);
      hit.addEventListener('focus', function () { tipFor(null); });
      hit.addEventListener('blur', hideTip);
      svg.append(hit);
    });
    svg.append(sv('line', { x1: m.l, x2: W - m.r, y1: y(0), y2: y(0), style: 'stroke:var(--line-strong);stroke-width:1' }));
    el.append(svg);

    // table view
    var tw = clear($('#supply-table'));
    var t = h('table', { cls: 't' });
    var hr = h('tr', {}, h('th', { text: '$bn' }));
    data.forEach(function (d) { hr.append(h('th', { text: d.cat })); });
    t.append(h('thead', {}, hr));
    var tb = h('tbody');
    data[0].segs.forEach(function (s, j) {
      var tr = h('tr', {}, h('td', { text: s.name }));
      data.forEach(function (d) { tr.append(h('td', { text: d.segs[j].v.toFixed(0) })); });
      tb.append(tr);
    });
    var tr = h('tr', { cls: 'sum' }, h('td', { text: 'Total' }));
    data.forEach(function (d) { tr.append(h('td', { text: d.total.toFixed(0) })); });
    tb.append(tr);
    var tr2 = h('tr', {}, h('td', { text: 'Base case total' }));
    data.forEach(function (d) { tr2.append(h('td', { text: d.base == null ? '–' : d.base.toFixed(0) })); });
    tb.append(tr2);
    t.append(tb); tw.append(t);
  }

  // ---------- reaction heatmap ----------
  var SHOCKS = [0, 25, 50, 100, 150, 200, 300];
  function renderReaction() {
    var S = state.S;
    var sw = E.sweepShock(S, SHOCKS);
    var key = clear($('#hm-key'));
    [0, 1, 2, 3].forEach(function (l) {
      key.append(h('span', { cls: 'k' }, h('i', { cls: 'sq lv' + l }), LEVEL_NAME[l]));
    });
    key.append(h('span', { cls: 'k muted', text: 'Defensive: buybacks, SPVs, equity. Retrench: capex cuts. Crisis: deep cuts, dividends.' }));
    var wrap = clear($('#heatmap'));
    var t = h('table', { cls: 'hm' });
    var hr = h('tr', {}, h('th', { cls: 'rowh', text: '' }));
    sw.forEach(function (c, i) {
      hr.append(h('th', {}, h('div', { text: 'IG ' + Math.round(c.ig) + 'bp' }), h('div', { cls: 'muted', style: 'font-weight:400', text: i === 0 ? 'your scenario' : '+' + c.shock + 'bp' })));
    });
    t.append(h('thead', {}, hr));
    var tb = h('tbody');
    ISS.forEach(function (I) {
      var tr = h('tr', {}, h('th', { cls: 'rowh' }, h('span', { cls: 'iss' }, h('i', { cls: 'sw', style: 'background:' + col(I) }), I.id)));
      sw.forEach(function (c, i) {
        var ys = c.r.issuers[I.id].years;
        var lvl = Math.max(ys[0].lvl, ys[1].lvl);
        var plan = I.supplier ? 1 : I.capex[0] + I.capex[1];
        var del = I.supplier ? null : (ys[0].capex + ys[1].capex) / plan;
        var rat = ys[1].rating;
        var b;
        if (I.supplier) b = 'AI rev ' + P(ys[1].aiRev / ys[1].aiRevBase);
        else b = 'capex ' + P(del);
        var moved = rat !== I.rating0;
        var cell = h('td', { cls: 'cell lv' + lvl + (i === 0 ? ' cur' : '') },
          h('span', { cls: 'a', text: LEVEL_NAME[lvl] === 'Business as usual' ? 'BAU' : LEVEL_NAME[lvl] }),
          h('span', { cls: 'b', text: b + (moved ? ' · ' + rat : '') }));
        var tipRows = [
          { label: 'Response 2027E–28E', value: LEVEL_NAME[lvl] },
          { label: '2027E spread', value: BP(ys[0].spread) },
          { label: '2028E rating', value: rat },
          { label: '2027E gross issuance', value: B(ys[0].gross) }
        ];
        if (!I.supplier) tipRows.push({ label: 'Capex delivered 27E–28E', value: P(del) });
        else tipRows.push({ label: 'AI revenue vs base 2028E', value: P(ys[1].aiRev / ys[1].aiRevBase) });
        var lv = leverSet(c.r, I.id).slice(0, 3);
        lv.forEach(function (x) { tipRows.push({ label: LEVER_SHORT[x.lever], value: B(x.amt) }); });
        cell.addEventListener('pointermove', function (ev) { showTip(ev.clientX, ev.clientY, I.name + ' at IG ' + Math.round(c.ig) + 'bp', tipRows); });
        cell.addEventListener('pointerleave', hideTip);
        tr.append(cell);
      });
      tb.append(tr);
    });
    var f1 = h('tr', {}, h('th', { cls: 'rowh', text: '2027E corporate issuance' }));
    var f2 = h('tr', {}, h('th', { cls: 'rowh', text: 'Capex delivered 27E–28E' }));
    sw.forEach(function (c) {
      f1.append(h('td', { cls: 'foot', text: B(c.r.agg[0].gross) }));
      var real = 0, plan = 0;
      ISS.forEach(function (I) { if (I.supplier) return; real += c.r.issuers[I.id].years[0].capex + c.r.issuers[I.id].years[1].capex; plan += I.capex[0] + I.capex[1]; });
      f2.append(h('td', { cls: 'foot', text: P(real / plan) }));
    });
    tb.append(f1); tb.append(f2);
    t.append(tb);
    wrap.append(t);
  }

  // ---------- line chart (mini / deep dive) ----------
  function lineChart(el, opt) {
    // opt: { xs: [labels], series: [{name, color, values, width}], height, yFmt, threshold:{v,label}, endLabels:[...], minY0:true }
    clear(el);
    var W = Math.max(220, el.clientWidth || 300), Ht = opt.height || 130;
    var m = { t: 12, r: opt.rpad || 58, b: 22, l: 38 };
    var all = [];
    opt.series.forEach(function (s) { s.values.forEach(function (v) { if (v != null) all.push(v); }); });
    if (opt.threshold) all.push(opt.threshold.v);
    var ax = axisMax(Math.max.apply(null, all) * 1.08, 3);
    var iw = W - m.l - m.r, ih = Ht - m.t - m.b;
    var x = function (i) { return m.l + (opt.xs.length === 1 ? iw / 2 : (i / (opt.xs.length - 1)) * iw); };
    var y = function (v) { return m.t + ih - (v / ax.max) * ih; };
    var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + Ht, width: '100%', role: 'img', 'aria-label': opt.label || 'line chart' });
    var g = sv('g', { class: 'grid' });
    for (var v = 0; v <= ax.max + 1e-9; v += ax.step) {
      g.append(sv('line', { x1: m.l, x2: m.l + iw, y1: y(v), y2: y(v) }));
      g.append(sv('text', { x: m.l - 6, y: y(v) + 4, 'text-anchor': 'end', class: 'lbl', text: opt.yFmt(v) }));
    }
    svg.append(g);
    opt.xs.forEach(function (lab, i) { svg.append(sv('text', { x: x(i), y: Ht - 6, 'text-anchor': i === 0 ? 'start' : i === opt.xs.length - 1 ? 'end' : 'middle', class: 'lbl', text: lab })); });
    if (opt.threshold) {
      svg.append(sv('line', { x1: m.l, x2: m.l + iw, y1: y(opt.threshold.v), y2: y(opt.threshold.v), style: 'stroke:var(--crit);stroke-width:1' }));
      svg.append(sv('text', { x: m.l + 4, y: y(opt.threshold.v) - 4, class: 'lbl-ink2', text: opt.threshold.label }));
    }
    opt.series.slice().reverse().forEach(function (s) {
      var pts = [];
      s.values.forEach(function (v, i) { if (v != null) pts.push(x(i) + ',' + y(v)); });
      svg.append(sv('polyline', { points: pts.join(' '), style: 'fill:none;stroke:' + s.color + ';stroke-width:' + (s.width || 2) + ';stroke-linejoin:round;stroke-linecap:round' }));
    });
    // end dot + label for the first (primary) series
    var p = opt.series[0], li = p.values.length - 1;
    svg.append(sv('circle', { cx: x(li), cy: y(p.values[li]), r: 4.5, style: 'fill:' + p.color + ';stroke:var(--surface);stroke-width:2' }));
    if (opt.endLabel) {
      svg.append(sv('text', { x: x(li) + 8, y: y(p.values[li]) + 4, class: 'lbl-ink', text: opt.endLabel[0] }));
      if (opt.endLabel[1]) svg.append(sv('text', { x: x(li) + 8, y: y(p.values[li]) + 17, class: 'lbl-ink2', text: opt.endLabel[1] }));
    }
    // crosshair
    var cross = sv('line', { x1: 0, x2: 0, y1: m.t, y2: m.t + ih, style: 'stroke:var(--line-strong);stroke-width:1', visibility: 'hidden' });
    svg.append(cross);
    var hit = sv('rect', { x: m.l - 10, y: 0, width: iw + 20, height: Ht, class: 'hit' });
    hit.addEventListener('pointermove', function (ev) {
      var bb = svg.getBoundingClientRect();
      var px = (ev.clientX - bb.left) * (W / bb.width);
      var i = Math.round(((px - m.l) / iw) * (opt.xs.length - 1));
      i = Math.max(0, Math.min(opt.xs.length - 1, i));
      cross.setAttribute('x1', x(i)); cross.setAttribute('x2', x(i)); cross.setAttribute('visibility', 'visible');
      var rows = opt.series.map(function (s) { return { label: s.name, value: s.values[i] == null ? '–' : opt.yFmt(s.values[i], true), color: s.color }; });
      if (opt.extra) opt.extra(i).forEach(function (r) { rows.push(r); });
      showTip(ev.clientX, ev.clientY, opt.title ? opt.title + ' · ' + opt.xs[i] : opt.xs[i], rows);
    });
    hit.addEventListener('pointerleave', function () { cross.setAttribute('visibility', 'hidden'); hideTip(); });
    svg.append(hit);
    el.append(svg);
  }

  // ---------- spreads small multiples ----------
  function renderSpreads(r) {
    var wrap = clear($('#multiples'));
    ISS.forEach(function (I) {
      var ys = r.issuers[I.id].years, bs = BASE.issuers[I.id].years;
      var card = h('div', { cls: 'mini' });
      var head = h('div', { cls: 'mini-head' }, h('span', { cls: 'iss' }, h('i', { cls: 'sw', style: 'background:' + col(I) }), I.name), h('span', { cls: 'r', text: I.rating0 + ' · ' + BP(I.spread0) + ' now' }));
      var c = h('div', { cls: 'chart' });
      card.append(head, c);
      wrap.append(card);
      var vals = [I.spread0].concat(ys.map(function (y) { return y.spread; }));
      var bvals = [I.spread0].concat(bs.map(function (y) { return y.spread; }));
      lineChart(c, {
        xs: ['Now', '27E', '28E', '29E'], height: 128, rpad: 60,
        series: [{ name: 'Scenario', color: col(I), values: vals }, { name: 'Base case', color: 'var(--line-strong)', values: bvals }],
        yFmt: function (v) { return Math.round(v) + (arguments[1] ? 'bp' : ''); },
        endLabel: [BP(vals[3]), ys[2].rating],
        title: I.name,
        label: I.name + ' spread path',
        extra: function (i) { return i === 0 ? [{ label: 'Rating', value: I.rating0 }] : [{ label: 'Model rating', value: ys[i - 1].rating }, { label: 'Market-implied', value: ys[i - 1].implied }]; }
      });
    });
  }

  // ---------- scorecard ----------
  function ratingChip(r0, r1) {
    var cls = 'chip' + (R.indexOf(r1) >= HY ? ' hy' : R.indexOf(r1) > R.indexOf(r0) ? ' dn' : '');
    return h('span', { cls: cls, text: r1 });
  }
  function renderScorecard(r) {
    var wrap = clear($('#scorecard'));
    var t = h('table', { cls: 't' });
    var cols = ['Issuer', 'Rating now, 27E, 28E, 29E', 'Mkt-implied 27E', 'Spread now / 27E / 29E', 'Adj. leverage now / peak', 'Trigger', 'Corp. debt 27–29E', 'SPV 27–29E', 'Equity 27–29E', 'Capex delivered', 'Levers pulled'];
    var hr = h('tr');
    cols.forEach(function (c, i) { hr.append(h('th', { cls: i === 1 ? 'lft' : i === 10 ? 'l' : '', text: c })); });
    t.append(h('thead', {}, hr));
    var tb = h('tbody');
    ISS.forEach(function (I) {
      var R0 = r.issuers[I.id], ys = R0.years;
      var rc = h('td', { cls: 'lft' }, h('span', { cls: 'chip', text: I.rating0 }));
      ys.forEach(function (y) { rc.append(ratingChip(I.rating0, y.rating)); });
      var peak = Math.max.apply(null, ys.map(function (y) { return y.lev; }));
      var plan = I.supplier ? null : sum(I.capex);
      var del = I.supplier ? '–' : P(sum(ys.map(function (y) { return y.capex; })) / plan);
      var lv = leverSet(r, I.id).slice(0, 4);
      var lc = h('td', { cls: 'l' });
      if (!lv.length) lc.append(h('span', { cls: 'muted', text: 'None' }));
      lv.forEach(function (x) { lc.append(h('span', { cls: 'chip', text: LEVER_SHORT[x.lever] + ' ' + B(x.amt) })); });
      var tr = h('tr', {},
        h('td', {}, h('span', { cls: 'iss' }, h('i', { cls: 'sw', style: 'background:' + col(I) }), I.name)),
        rc,
        h('td', {}, ratingChip(I.rating0, ys[0].implied)),
        h('td', { text: Math.round(I.spread0) + ' / ' + Math.round(ys[0].spread) + ' / ' + Math.round(ys[2].spread) }),
        h('td', { text: X(R0.lev0) + ' / ' + X(peak) }),
        h('td', { text: X(I.trig) }),
        h('td', { text: B(totals(r, I.id, 'gross')) }),
        h('td', { text: B(totals(r, I.id, 'spv')) }),
        h('td', { text: B(totals(r, I.id, 'eq')) }),
        h('td', { text: del }),
        lc
      );
      tb.append(tr);
    });
    t.append(tb);
    wrap.append(t);
  }

  // ---------- deep dives ----------
  function renderTabs() {
    var tabs = clear($('#tabs'));
    ['ORCL', 'AVGO', 'SPCX'].forEach(function (id) {
      var I = E.byId(id);
      var b = h('button', { cls: 'tab', role: 'tab', type: 'button', id: 'tab-' + id, 'aria-selected': String(state.deep === id), 'aria-controls': 'deep-body', onclick: function () { state.deep = id; renderTabs(); renderDeep(lastRun); } },
        h('i', { cls: 'sw', style: 'background:' + col(I) }), I.name);
      tabs.append(b);
    });
  }
  function suTable(I, ys) {
    var t = h('table', { cls: 't' });
    var hr = h('tr', {}, h('th', { text: '$bn' }));
    ys.forEach(function (y) { hr.append(h('th', { text: y.year + 'E' })); });
    t.append(h('thead', {}, hr));
    var tb = h('tbody');
    function row(label, f, cls) {
      var tr = h('tr', cls ? { cls: cls } : {}, h('td', { cls: 'l', text: label }));
      ys.forEach(function (y) { var v = f(y); tr.append(h('td', { text: v == null ? '–' : (Math.abs(v) < 0.05 ? '0' : v.toFixed(1)) })); });
      tb.append(tr);
    }
    function net(y) { return (y.liqBuild || 0) + (y.surplus || 0) - (y.cashUse || 0); }
    function section(label) { var tr = h('tr', { cls: 'sum' }, h('td', { cls: 'l', text: label })); ys.forEach(function () { tr.append(h('td', { text: '' })); }); tb.append(tr); }
    section('Uses');
    row('Capex on balance sheet', function (y) { return y.capexCash; });
    row('Dividends + buybacks', function (y) { return y.div + y.bb; });
    row('Debt maturities', function (y) { return y.mats; });
    if (I.supplier) { row('Guarantee cash calls', function (y) { return y.payout || 0; }); row('Debt-funded M&A', function (y) { return y.ma || 0; }); }
    row('Cash build', function (y) { return Math.max(0, net(y)); });
    section('Sources');
    row('Operating cash flow', function (y) { return y.ocf; });
    if (I.id === 'ORCL') row('Customer prepayments / BYOC', function (y) { return y.cust; });
    row('Equity issued', function (y) { return y.eq; });
    row('Cash drawdown', function (y) { return Math.max(0, -net(y)); });
    row('New debt (gross)', function (y) { return y.gross; });
    row('Total', function (y) { return y.ocf + (y.cust || 0) + y.eq + Math.max(0, -net(y)) + y.gross; }, 'sum');
    if (!I.supplier) row('Memo: capex via SPVs / leases', function (y) { return y.offCapex + y.leaseCapex; });
    t.append(tb);
    return h('div', { cls: 'tscroll' }, t);
  }
  function factList(id) {
    var dl = h('dl', { cls: 'kv' });
    FACTS[id].forEach(function (f) {
      dl.append(h('dt', { text: f[0] }), h('dd', {}, f[1], h('span', { cls: f[2] === 'F' ? 'tagF' : 'tagE', title: f[2] === 'F' ? 'Fact, sourced' : 'Estimate', text: f[2] === 'F' ? 'fact' : 'est.' })));
    });
    return dl;
  }
  var TAGNAME = { I: 'inference', M: 'model output', E: 'model assumption', F: 'fact' };
  function notesBlock(id) {
    var n = NOTES[id];
    var d = h('div', { cls: 'notes' });
    d.append(h('h4', { text: 'Thesis' }), h('p', { text: n.thesis }));
    d.append(h('h4', { text: 'Key debates' }));
    var ul = h('ul');
    n.debates.forEach(function (x) { ul.append(h('li', {}, h('b', { text: x[0] + ' ' }), x[1], h('span', { cls: x[2] === 'I' ? 'tagI' : 'tagE', text: TAGNAME[x[2]] }))); });
    d.append(ul);
    d.append(h('h4', { text: 'What to watch' }));
    var ul2 = h('ul');
    n.watch.forEach(function (x) { ul2.append(h('li', { text: x })); });
    d.append(ul2);
    return d;
  }
  function reactionLog(ys) {
    var d = h('div', { cls: 'log' });
    ys.forEach(function (y) {
      var line = h('div', {});
      line.append(h('span', { cls: 'lvpill lv' + y.lvl, text: LEVEL_NAME[y.lvl] }));
      if (!y.log.some(function (l) { return l.amt > 0.5; })) line.append(h('span', { cls: 'muted', text: 'No levers pulled.' }));
      y.log.forEach(function (l) { if (l.amt > 0.5) line.append(h('span', { cls: 'chip', text: LEVER_SHORT[l.lever] + ' ' + B(l.amt) })); });
      var why = [];
      if (y.qualHit) why.push('qualitative downgrade');
      if (y.fcfHit) why.push('FCF-path downgrade');
      if (y.down > 0) why.push('leverage downgrade');
      if (y.up) why.push('upgrade');
      if (why.length) line.append(h('span', { cls: 'chip hy', text: why.join(', ') }));
      d.append(h('div', { cls: 'yr' }, h('b', { text: y.year + 'E' }), line));
    });
    return d;
  }
  function tileRow(items) {
    var t = h('div', { cls: 'tiles' });
    items.forEach(function (x) { t.append(h('div', { cls: 'tile' }, h('span', { cls: 'lab', text: x[0] }), h('span', { cls: 'val', text: x[1] }), h('span', { cls: 'sub', text: x[2] }))); });
    return t;
  }

  var lastRun = null;
  function renderDeep(r) {
    var id = state.deep, I = E.byId(id);
    var body = clear($('#deep-body'));
    var R0 = r.issuers[id], ys = R0.years, bs = BASE.issuers[id].years;
    var peak = Math.max.apply(null, ys.map(function (y) { return y.lev; }));
    var worst = ys.reduce(function (w, y) { return R.indexOf(y.rating) > R.indexOf(w) ? y.rating : w; }, I.rating0);

    if (id === 'ORCL') {
      body.append(tileRow([
        ['Rating path', I.rating0 + ' to ' + ys[2].rating, worst !== ys[2].rating ? 'Low point ' + worst : (R.indexOf(worst) >= HY ? 'Fallen angel' : 'Holds investment grade')],
        ['2028E FCF (S&P test)', B(ys[1].fcf), 'Test: credible path to positive by FY29'],
        ['Adj. leverage peak', X(peak), 'Trigger 4.5x · today ' + X(R0.lev0)],
        ['Capital raised 2027E–29E', B(totals(r, id, 'gross') + totals(r, id, 'eq')), B(totals(r, id, 'gross')) + ' debt · ' + B(totals(r, id, 'eq')) + ' equity']
      ]));
    } else if (id === 'AVGO') {
      body.append(tileRow([
        ['2028E AI revenue', B(ys[1].aiRev), 'Base ' + B(bs[1].aiRev) + ' · mgmt outline $230bn'],
        ['Guarantee exposure', B(ys[2].rvg), 'Weight in adj. debt ' + P(ys[2].rvgW)],
        ['FCF 2027E–29E', B(totals(r, id, 'fcf')), 'Cash calls ' + B(totals(r, id, 'payout'))],
        ['Rating 2029E', ys[2].rating, 'Leverage peak ' + X(peak) + ' vs ' + X(I.trig) + ' trigger']
      ]));
    } else {
      body.append(tileRow([
        ['2027E funding gap', B(ys[0].capexCash - ys[0].ocf), 'Capex ' + B(ys[0].capexCash) + ' on balance sheet vs OCF ' + B(ys[0].ocf)],
        ['New debt 2027E–29E', B(totals(r, id, 'gross')), 'Equity ' + B(totals(r, id, 'eq'))],
        ['Rating 2029E', ys[2].rating, ys.some(function (y) { return y.qualHit; }) ? 'Cut on AI revenue quality' : 'Leverage peak ' + X(peak)],
        ['Cash end-2029E', B(ys[2].cash), 'From ~$62bn at YE-26E']
      ]));
    }

    var two = h('div', { cls: 'two' });
    var left = h('div', { cls: 'card', style: 'padding:14px' }, h('h3', { text: 'Adjusted leverage vs downgrade trigger' }));
    var lc = h('div', { cls: 'chart' });
    left.append(h('div', { cls: 'legend' }, h('span', {}, h('i', { cls: 'lk', style: 'background:' + col(I) }), 'Scenario'), h('span', {}, h('i', { cls: 'lk', style: 'background:var(--line-strong)' }), 'Base case'), h('span', {}, h('i', { cls: 'lk', style: 'background:var(--crit)' }), 'Downgrade trigger')), lc);
    two.append(left);

    var right = h('div', { cls: 'card', style: 'padding:14px' });
    two.append(right);
    body.append(two);

    lineChart(lc, {
      xs: ['Now', '27E', '28E', '29E'], height: 190, rpad: 62,
      series: [{ name: 'Scenario', color: col(I), values: [R0.lev0].concat(ys.map(function (y) { return y.lev; })) }, { name: 'Base case', color: 'var(--line-strong)', values: [BASE.issuers[id].lev0].concat(bs.map(function (y) { return y.lev; })) }],
      threshold: { v: I.trig, label: 'Trigger ' + X(I.trig) },
      yFmt: function (v) { return v.toFixed(1) + 'x'; },
      endLabel: [X(ys[2].lev), ys[2].rating], title: I.name + ' adj. leverage', label: I.name + ' adjusted leverage path'
    });

    if (id === 'ORCL') {
      right.append(h('h3', { text: 'Fallen-angel map: 2028E rating' }), h('p', { cls: 'ink2', style: 'font-size:12.5px', text: 'Share of OpenAI commitments honored (columns) against the IG spread regime (rows). Everything else is held at your scenario. Cells show the 2028E rating and adjusted leverage.' }));
      var honors = [1, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4];
      var igs = [90, 120, 150, 200, 250, 300];
      var grid = E.gridORCL(state.S, honors, igs);
      var t = h('table', { cls: 'hm compact' });
      var hr = h('tr', {}, h('th', { cls: 'rowh', text: 'IG OAS' }));
      honors.forEach(function (x) { hr.append(h('th', { text: P(x) })); });
      t.append(h('thead', {}, hr));
      var tb = h('tbody');
      var ch = honors.reduce(function (b, x) { return Math.abs(x - state.S.honor) < Math.abs(b - state.S.honor) ? x : b; }, honors[0]);
      var ci = igs.reduce(function (b, x) { return Math.abs(x - state.S.igPeak) < Math.abs(b - state.S.igPeak) ? x : b; }, igs[0]);
      grid.forEach(function (row) {
        var tr = h('tr', {}, h('th', { cls: 'rowh', text: row[0].ig + 'bp' }));
        row.forEach(function (c) {
          var y1 = c.r.issuers.ORCL.years[1];
          var notch = Math.max(0, R.indexOf(y1.rating) - R.indexOf('BBB-'));
          var lv = Math.min(3, notch === 0 ? 0 : notch + 1);
          var cell = h('td', { cls: 'cell lv' + lv + (c.honor === ch && c.ig === ci ? ' cur' : '') }, h('span', { cls: 'a', text: y1.rating }), h('span', { cls: 'b', text: X(y1.lev) }));
          cell.addEventListener('pointermove', function (ev) { showTip(ev.clientX, ev.clientY, 'OpenAI honors ' + P(c.honor) + ' · IG ' + c.ig + 'bp', [{ label: '2028E rating', value: y1.rating }, { label: 'Adj. leverage', value: X(y1.lev) }, { label: '2028E FCF', value: B(y1.fcf) }, { label: '2028E spread', value: BP(y1.spread) }]); });
          cell.addEventListener('pointerleave', hideTip);
          tr.append(cell);
        });
        tb.append(tr);
      });
      t.append(tb);
      right.append(h('div', { cls: 'tscroll' }, t));
      right.append(h('div', { cls: 'hmkey' }, h('span', { cls: 'k' }, h('i', { cls: 'sq lv0' }), 'Holds BBB-'), h('span', { cls: 'k' }, h('i', { cls: 'sq lv2' }), 'BB+ (fallen angel)'), h('span', { cls: 'k' }, h('i', { cls: 'sq lv3' }), 'BB or lower'), h('span', { cls: 'k muted', text: 'Outlined: nearest to your scenario' })));
    } else if (id === 'AVGO') {
      right.append(h('h3', { text: 'AI revenue: scenario, base and management outline' }));
      var c2 = h('div', { cls: 'chart' });
      right.append(h('div', { cls: 'legend' }, h('span', {}, h('i', { cls: 'lk', style: 'background:' + col(I) }), 'Scenario'), h('span', {}, h('i', { cls: 'lk', style: 'background:var(--line-strong)' }), 'Base case'), h('span', {}, h('i', { cls: 'lk', style: 'background:var(--ink-2)' }), 'Management outline')), c2);
      lineChart(c2, {
        xs: ['FY26', '27E', '28E', '29E'], height: 190, rpad: 62,
        series: [
          { name: 'Scenario', color: col(I), values: [58].concat(ys.map(function (y) { return y.aiRev; })) },
          { name: 'Base case', color: 'var(--line-strong)', values: [58].concat(bs.map(function (y) { return y.aiRev; })) },
          { name: 'Mgmt outline', color: 'var(--ink-2)', values: [58].concat(I.aiRevMgmt), width: 1.5 }
        ],
        yFmt: function (v) { return '$' + Math.round(v) + (arguments[1] ? 'bn' : ''); },
        endLabel: [B(ys[2].aiRev), 'scenario'], title: 'Broadcom AI revenue', label: 'Broadcom AI revenue paths',
        extra: function (i) { return i === 0 ? [] : [{ label: 'Customer capex delivered', value: P(ys[i - 1].capexIdx) }]; }
      });
    } else {
      right.append(h('h3', { text: 'Funding gap: capex on balance sheet vs operating cash flow' }));
      var c3 = h('div', { cls: 'chart' });
      right.append(h('div', { cls: 'legend' }, h('span', {}, h('i', { cls: 'lk', style: 'background:' + col(I) }), 'Capex on balance sheet'), h('span', {}, h('i', { cls: 'lk', style: 'background:var(--ink-2)' }), 'Operating cash flow')), c3);
      lineChart(c3, {
        xs: ['2026E', '27E', '28E', '29E'], height: 190, rpad: 62,
        series: [
          { name: 'Capex on BS', color: col(I), values: [86].concat(ys.map(function (y) { return y.capexCash; })) },
          { name: 'Operating cash flow', color: 'var(--ink-2)', values: [23].concat(ys.map(function (y) { return y.ocf; })) }
        ],
        yFmt: function (v) { return '$' + Math.round(v) + (arguments[1] ? 'bn' : ''); },
        endLabel: [B(ys[2].capexCash), 'capex'], title: 'SpaceX', label: 'SpaceX capex vs operating cash flow',
        extra: function (i) { return i === 0 ? [{ label: 'Note', value: '2026E: 9M actual + Q4 guide' }] : [{ label: 'New debt', value: B(ys[i - 1].gross) }, { label: 'Equity', value: B(ys[i - 1].eq) }]; }
      });
    }

    var three = h('div', { cls: 'two' });
    three.append(h('div', { cls: 'card', style: 'padding:14px' }, h('h3', { text: 'Sources and uses' }), suTable(I, ys)));
    three.append(h('div', { cls: 'card', style: 'padding:14px' }, h('h3', { text: 'Reaction function in this scenario' }), reactionLog(ys), h('p', { cls: 'ink2', style: 'font-size:12.5px', text: PLAYBOOK[id] })));
    body.append(three);

    var four = h('div', { cls: 'two' });
    four.append(h('div', { cls: 'card', style: 'padding:14px' }, h('h3', { text: 'Capital structure and facts' }), factList(id)));
    four.append(h('div', { cls: 'card', style: 'padding:14px' }, h('h3', { text: 'Analyst view' }), notesBlock(id)));
    body.append(four);
  }

  // ---------- playbooks ----------
  function renderPlaybook() {
    var wrap = clear($('#playbook-table'));
    var t = h('table', { cls: 't' });
    var hr = h('tr');
    ['Issuer', 'Now', 'Normal', 'Defensive at', 'Retrench at', 'Crisis at', 'Lever order', 'Agency line'].forEach(function (c, i) { hr.append(h('th', { cls: i >= 6 ? 'l' : '', text: c })); });
    t.append(h('thead', {}, hr));
    var tb = h('tbody');
    ISS.forEach(function (I) {
      var rx = I.react;
      tb.append(h('tr', {},
        h('td', {}, h('span', { cls: 'iss' }, h('i', { cls: 'sw', style: 'background:' + col(I) }), I.name)),
        h('td', { text: BP(I.spread0) }),
        h('td', { text: BP(I.normal) }),
        h('td', { text: BP(I.normal + rx.soft) }),
        h('td', { text: BP(I.normal + rx.hard) }),
        h('td', { text: BP(I.normal + rx.crisis) }),
        h('td', { cls: 'l', style: 'min-width:280px;max-width:420px', text: PLAYBOOK[I.id] }),
        h('td', { cls: 'l', style: 'min-width:200px;max-width:300px', text: I.ratingTxt + '. ' + I.trigTxt + '.' })
      ));
    });
    t.append(tb);
    wrap.append(t);
  }

  // ---------- desk view ----------
  function renderCalls() {
    var wrap = clear($('#calls'));
    var b0 = BASE.agg[0];
    var five = ['ORCL', 'META', 'AMZN', 'GOOGL', 'MSFT'];
    var corp5 = sum(five.map(function (id) { return BASE.issuers[id].years[0].gross; }));
    var ap = AIRPOCKET;
    var eff = ISS.map(function (I) {
      var w = Math.max.apply(null, ap.issuers[I.id].years.map(function (y) { return y.spread; })) - I.spread0;
      return { I: I, w: w, per: w / I.spread0 };
    }).sort(function (a, b) { return b.per - a.per; });
    var oy = ap.issuers.ORCL.years;
    var calls = [
      { c: 'High', cls: 'conv-h', tag: 'Inference', title: 'Corporate supply undershoots the Street; off-balance-sheet supply overshoots.',
        body: 'Base 2027E corporate issuance from the five hyperscalers is ' + B(corp5) + ' against a Street estimate near $400bn, while SPV and project debt adds ' + B(b0.spv) + '. Equity (Alphabet, Oracle) and partner capital (Meta, Oracle, SpaceX) are taking the marginal dollar. The pressure moves from the IG index to insurers, private credit and ABS-style paper. Watch SPV pricing against parents: El Paso priced about 40bp wide of Hyperion.' },
      { c: 'High', cls: 'conv-h', tag: 'Model + inference', title: 'For the AA hyperscalers, widening is self-correcting. For Oracle and the neoclouds it is not.',
        body: 'Spread shocks alone barely move Microsoft, Alphabet or Amazon capex in the reaction map. Demand does. When they cut, they turn free-cash-flow positive within a year and supply collapses (air-pocket 2028E corporate issuance: ' + B(ap.agg[1].gross) + '). Oracle cannot cut its lease commencements, and CoreWeave cannot cut its debt service. Technical widening in AA paper after jumbo deals is something to fade.' },
      { c: 'Medium-high', cls: 'conv-h', tag: 'Model output', title: 'Oracle’s rating is a call on OpenAI, not on spreads.',
        body: 'Across the fallen-angel map, the IG regime barely changes Oracle’s 2028E rating because Oracle cuts GPU capex as spreads widen. OpenAI’s payment rate decides it. At ~300bp, Oracle CDS already sits in BB territory on our curve. In the air pocket it peaks near ' + BP(Math.max.apply(null, oy.map(function (y) { return y.spread; }))) + '; in base it drifts to ~280bp. The asymmetry favors owning protection only if you have a view on OpenAI’s funding.' },
      { c: 'Medium', cls: 'conv-m', tag: 'Model output', title: 'Widening per unit of carry in an AI air pocket: ' + eff.slice(0, 3).map(function (e) { return e.I.id + ' ' + sgn(e.w, BP); }).join(', ') + '.',
        body: 'Measured as peak air-pocket widening divided by today’s spread, ' + eff[0].I.name + ' gives the most convexity per bp of carry (' + (eff[0].per).toFixed(2) + '×), then ' + eff[1].I.name + ' (' + eff[1].per.toFixed(2) + '×) and ' + eff[2].I.name + ' (' + eff[2].per.toFixed(2) + '×). Broadcom widens on premium, not on default risk: its FCF stays strongly positive in every preset.' },
      { c: 'Medium-low', cls: 'conv-m', tag: 'Speculation', title: 'SpaceX equity is the shock absorber for SpaceX credit.',
        body: 'While the stock holds near $2tn, the AI build is equity-funded at the margin and bonds are priced for governance more than leverage. Model leverage stays under 2x in every preset. The risk to watch is a joint equity drawdown and AI revenue miss, which removes both cushions at once.' }
    ];
    calls.forEach(function (c) {
      wrap.append(h('div', { cls: 'call' },
        h('div', {}, h('div', { cls: 'conv ' + c.cls, text: c.c }), h('div', { cls: 'muted', style: 'font-size:11.5px', text: c.tag })),
        h('div', {}, h('h3', { text: c.title }), h('p', { cls: 'ink2', style: 'margin-top:4px', text: c.body }))));
    });
  }

  // ---------- gameplan ----------
  function renderGameplan() {
    var wrap = clear($('#phases'));
    var ph = [
      ['v1 framework', 'Done today', 'Seven issuers, five presets, reaction functions, agency triggers, supply-to-spread feedback, Oracle fallen-angel map, Broadcom capex linkage, SpaceX funding gap.'],
      ['Harden the data', 'Week 1', 'Replace every estimate tag with filings: bond-level maturity ladders and coupons (TRACE, Bloomberg), lease commencement schedules from 10-K/10-Q notes, CDS curves by tenor. Add CoreWeave and Nebius as a neocloud block, since they are the transmission channel today.'],
      ['Calibrate', 'Week 2', 'Regress issuer spreads on leverage, supply and AI equity beta over 2025–26. Back-test the reaction functions against what issuers actually did in 2026: Alphabet’s $80bn equity raise, Amazon’s no-more-2026-debt pledge, Oracle’s ATM, Meta’s SPVs.'],
      ['Earnings loop', 'Oct 28–30, then December', 'Microsoft, Alphabet, Meta and Amazon give 2027 capex guides next week. That resets the base case. Oracle Q2 FY27 and Broadcom Q4 FY26 follow in December. Each print: update inputs, re-run, publish the deltas.'],
      ['Trade expression', 'Week 3+', 'Map scenarios to instruments (CDS, cash bonds by tenor, equity), size per the book’s risk rules, and add a trigger monitor: Oracle CDS above 350bp, IG above 130bp, OpenAI run-rate, SPV new-issue concessions.']
    ];
    ph.forEach(function (p, i) {
      wrap.append(h('div', { cls: 'phase' }, h('div', { cls: 'n', text: String(i + 1) }), h('div', {}, h('h3', {}, p[0], h('span', { cls: 'st', text: p[1] })), h('p', { cls: 'ink2', style: 'margin-top:3px', text: p[2] }))));
    });
    var q = h('div', { cls: 'prose', style: 'margin-top:12px' }, h('h3', { text: 'Decisions for you on the next pass' }));
    var ol = h('ol');
    [
      'Base capex: keep our 2027E paths (Microsoft $220bn, Alphabet $265bn, Amazon $275bn, Meta $200bn, Oracle $94bn, SpaceX $110bn) or load your own?',
      'OpenAI exposure: should Microsoft’s Azure commitments and Amazon’s $38bn deal carry more of the OpenAI shock?',
      'Neoclouds: do you want CoreWeave and Nebius modeled as issuers? That is where the stress is today.',
      'Instruments: do you trade CDS, cash bonds or equity? The output layer changes with the answer.',
      'Granularity: quarterly for 2027, or is annual enough?'
    ].forEach(function (x) { ol.append(h('li', { text: x })); });
    q.append(ol);
    wrap.append(q);
  }

  // ---------- method ----------
  function renderMethod() {
    var m = clear($('#method-body'));
    m.append(h('p', { text: 'Each projection year runs the same loop for every issuer. Planned capex is adjusted for AI demand. The issuer reads its own spread and pulls levers in order. Debt fills the remaining gap, subject to market access. Adjusted leverage sets the modeled rating, and the rating plus market supply sets next year’s spread.' }));
    var pre = h('pre', { cls: 'mono', style: 'white-space:pre-wrap;font-size:12px;background:var(--surface-2);padding:12px;border-radius:5px;margin:0;overflow-x:auto' });
    pre.textContent = [
      'OCF            = EBITDA × cash conversion − Δinterest × (1 − 15% tax) − SPV rent (11% of SPV debt)',
      'Debt need      = on-BS capex + dividends + buybacks + maturities + liquidity build − OCF − customer funding − equity',
      'Adj. debt      = debt + leases + w × SPV debt (+ guarantees for AVGO) − 75% × cash above minimum',
      'Rating         = today + 1 notch per step above trigger (2-yr avg leverage) + FCF test + qualitative triggers',
      'Spread         = rating curve × (IG/85)^β + today’s residual × AI premium + supply premium + own-issue premium + fallen-angel premium',
      'Supply premium = 12bp per $100bn of (corporate + ½ SPV) AI supply above $250bn a year',
      'Reaction level = (decision spread − normal spread) against issuer thresholds × tolerance',
      'AVGO AI rev    = base × (customer capex delivered)^1.3, with customers weighted GOOGL 35%, META 15%, OpenAI 15%, Anthropic 15%, others 20%'
    ].join('\n');
    m.append(pre);
    m.append(h('h3', { text: 'Calibration points' }));
    var ul = h('ul');
    [
      'Base 2027E supply sits between 2026E (~$240bn corporate) and the Street’s ~$400bn for five hyperscalers, because equity and SPVs take a share.',
      'Rating curve at IG 85bp matches 2024–26 bucket spreads. Bucket betas to the index follow 2008 and 2020, with AAA–AA moving less than the index and BBB/BB about one-for-one.',
      'Today’s residual over the rating curve is the market’s AI premium: about 140bp for Oracle, 70bp SpaceX, 50bp Meta, 45bp Broadcom.',
      'Oracle thresholds sit above today’s 300bp for capex cuts, because at 300bp Oracle is issuing equity and leaning on prepayments, not cutting its $90–95bn guide.',
      'Own-issue premium: ~35bp per 100% of the existing debt stack issued in a year, capped at 30bp. Amazon’s July deal moved its 30-year bond ~20bp.'
    ].forEach(function (x) { ul.append(h('li', { text: x })); });
    m.append(ul);
    m.append(h('h3', { text: 'Known limitations of v1' }));
    var ul2 = h('ul');
    [
      'Annual steps and one blended 5-year spread per issuer, with no tenor curve and no CDS-to-cash basis.',
      'Starting balance sheets are rolled forward to YE-26E with estimates. Fiscal years are calendarized.',
      'Equity issuance is price-insensitive within its capacity. In reality dilution cost rises as the stock falls.',
      'SPV terms are simplified to 85% debt funding, 11% annual rent and a weight in adjusted debt that rises as chip values fall.',
      'Agency behavior is mechanical. Real committees weigh more factors and move with lags.'
    ].forEach(function (x) { ul2.append(h('li', { text: x })); });
    m.append(ul2);

    m.append(h('h3', { text: 'Base inputs by issuer' }));
    var t = h('table', { cls: 't' });
    var hr = h('tr');
    ['Issuer', 'Debt YE-26E', 'Leases', 'SPV / guar.', 'Cash', 'EBITDA 26E', 'EBITDA 27E/28E/29E', 'Capex plan 27E/28E/29E', 'Trigger'].forEach(function (c) { hr.append(h('th', { text: c })); });
    t.append(h('thead', {}, hr));
    var tb = h('tbody');
    ISS.forEach(function (I) {
      var eb = I.supplier ? BASE.issuers[I.id].years.map(function (y) { return Math.round(y.ebitda); }).join(' / ') + ' (model)' : I.ebitda.join(' / ');
      var cp = I.supplier ? '~1% of revenue' : I.capex.join(' / ');
      tb.append(h('tr', {},
        h('td', {}, h('span', { cls: 'iss' }, h('i', { cls: 'sw', style: 'background:' + col(I) }), I.name)),
        h('td', { text: '$' + I.debt0 }), h('td', { text: '$' + I.leases0 }), h('td', { text: '$' + (I.offbs0 || I.rvg0 || 0) }), h('td', { text: '$' + I.cash0 }),
        h('td', { text: '$' + I.ebitda26 }), h('td', { text: eb }), h('td', { text: cp }), h('td', { text: X(I.trig) })));
    });
    t.append(tb);
    m.append(h('div', { cls: 'tscroll' }, t));

    m.append(h('h3', { text: 'Sources' }));
    var ol = h('ol', { cls: 'srcs' });
    SOURCES.forEach(function (s) { ol.append(h('li', {}, h('a', { href: s[1], target: '_blank', rel: 'noopener', text: s[0] }))); });
    m.append(ol);
    m.append(h('p', { cls: 'muted', style: 'font-size:12px', text: 'Fact tags mark sourced figures. Estimate tags mark analyst assumptions to be replaced in the data-hardening phase. Several sources are secondary reports; figures differ across outlets and should be checked against filings before trading.' }));
  }

  // ---------- render loop ----------
  var pending = false;
  function schedule() { if (pending) return; pending = true; requestAnimationFrame(function () { pending = false; render(); }); }
  function render() {
    var r = E.run(state.S);
    lastRun = r;
    renderSummary(r);
    renderSupply(r);
    renderReaction();
    renderSpreads(r);
    renderScorecard(r);
    renderDeep(r);
    renderCalls();
  }

  function init() {
    renderTape();
    buildControls();
    syncControls();
    renderTabs();
    renderPlaybook();
    renderGameplan();
    renderMethod();
    var hash = (location.hash || '').replace('#', '').toUpperCase();
    if (hash === 'ORCL' || hash === 'AVGO' || hash === 'SPCX') { state.deep = hash; renderTabs(); }
    render();
    var rt;
    window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(render, 150); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
