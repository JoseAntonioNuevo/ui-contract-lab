'use strict'
/* UI Contract Lab. Hand-written reconstructions with synthetic data.
   Findings are read back from the rendered specimens on every change. */
;(() => {
  const $ = id => document.getElementById(id)
  function el(tag, props = {}, ...kids) {
    const node = document.createElement(tag)
    for (const [key, value] of Object.entries(props)) {
      if (value === false || value == null) continue
      if (key === 'class') node.className = value
      else node.setAttribute(key, value === true ? '' : value)
    }
    node.append(...kids.filter(kid => kid != null))
    return node
  }

  const TARGET = 'O-352'
  const orders = (target = 'Delayed') => [
    ['O-301', 'Night train', 'On time'],
    ['O-318', 'Stoneware', 'Delivered'],
    ['O-335', 'Spring collection', 'On time'],
    [TARGET, 'Trail shoes', target],
    ['O-369', 'Citrus box', 'On time'],
    ['O-386', 'Camera kit', 'Delivered']
  ].map(([id, name, status]) => ({ id, name, status }))

  const LONG = [
    'North Pier Wholesale Distribution Centre',
    'After Hours International Express Delivery',
    'River Valley Packaging and Shipping Supplies'
  ]

  // Case 1. The only difference between the two sides.
  const SEVERITY = new Map([
    ['On time', 'ok'], ['Delivered', 'ok'], ['Delayed', 'late'], ['Lost', 'attention']
  ])
  const originalTone = status => status === 'Delayed' ? 'late' : 'ok'
  const repairedTone = status => SEVERITY.get(status) ?? 'unknown'

  const finding = (tone, title, text) => ({ tone, title, text })

  function row(item, action, { tone, inline, note, label } = {}) {
    const status = tone
      ? el('span', { class: 'tag', 'data-tone': tone, 'data-status': item.id }, item.status)
      : inline ? el('span', { class: 'st', 'data-late': item.status === 'Delayed' }, item.status) : null
    return el('li', { class: 'row', 'data-row': item.id, 'data-late': item.status === 'Delayed' },
      el('div', { class: 'copy' },
        el('p', { class: 'name' }, item.name),
        el('p', { class: 'meta' }, item.id, inline ? status : null, note ? el('span', { class: 'why' }, note) : null)),
      inline ? el('span') : status,
      el('button', { type: 'button', 'data-open': item.id, 'aria-label': label }, action))
  }

  function frame(title, summary, rows, kind = '') {
    const log = el('p', { class: 'log' }, 'No action yet')
    const node = el('div', { class: 'frame ' + kind },
      el('div', { class: 'app-head' }, el('b', {}, title), el('span', {}, ...summary)),
      el('ul', {}, ...rows), log)
    node.addEventListener('click', event => {
      const button = event.target.closest('[data-open]')
      if (button) log.textContent = 'Opened ' + button.dataset.open
    })
    return node
  }

  const CASES = {
    severity: {
      title: 'Why is a lost order green?',
      lede: 'Order O-352 gets a new status. Look at the label, then at its colour.',
      legend: 'Status of O-352',
      fixtures: [['lost', 'Lost'], ['packed', 'Packed'], ['delayed', 'Delayed'], ['delivered', 'Delivered']],
      contract: 'Every status has an explicit severity. A value nobody has mapped says so.',
      authored: 'Both lists are hand-written and all records are invented. The original keeps the rule we found in one generated component, where only Delayed was handled and everything else turned green.',
      observed: 'When we changed one status to a new priority value, 57 of 60 variants gave it the same measured style as at least one ordinary status. That does not mean 57 green labels. The original brief listed three statuses, so the new value extends the contract.',
      code: {
        original: 'tone = status === "Delayed"\n  ? "late" : "ok"',
        repaired: 'tone = severity.get(status)\n  ?? "unknown"'
      },
      build(side, fixture) {
        const status = this.fixtures.find(([key]) => key === fixture)[1]
        const tone = side === 'original' ? originalTone : repairedTone
        const items = orders(status)
        return frame('Dispatch', [items.length + ' orders'], items.map(item => {
          const value = tone(item.status)
          return row(item, 'Track', {
            tone: value, label: 'Track ' + item.id,
            note: value === 'attention' ? 'Needs review' : value === 'unknown' ? 'New status' : null
          })
        }))
      },
      check(node, side, fixture) {
        const look = id => {
          const style = getComputedStyle(node.querySelector(`[data-status="${id}"]`))
          return [style.color, style.backgroundColor, style.boxShadow].join()
        }
        const status = node.querySelector(`[data-status="${TARGET}"]`).textContent
        const shared = look(TARGET) === look('O-318')
        if (fixture === 'delivered') return finding('holds', 'Delivered is green.', 'That is the intended meaning.')
        if (shared) return finding('risk', `${status} looks like Delivered.`, 'It fell through to the positive default.')
        return finding('holds', `${status} has its own style.`,
          side === 'original' ? 'This is the one status the rule handles.'
            : SEVERITY.has(status) ? 'The map gives it a severity.' : 'The interface shows that no severity is mapped.')
      }
    },

    hierarchy: {
      title: 'What does red mean when seven orders are late?',
      lede: 'One red button can point to a problem. Add more late orders and see what still stands out.',
      legend: 'Delayed orders',
      fixtures: [['0', '0'], ['1', '1'], ['7', '7']],
      contract: 'The summary carries the emphasis. Track keeps one style because its job never changes.',
      authored: 'Both lists are hand-written. The repair is a product decision, shown here as one reasonable option. For a single exception, the red button can also be a sound choice.',
      observed: 'In 23 of 60 variants, an exception changed the button background. The other 37 kept one background. That count describes the variants and is not a defect rate. Speed and preference were not measured.',
      code: {
        original: '.late, .late button {\n  background: red-tones\n}',
        repaired: '.late .status { color: red }\nsummary = `${count} delayed`'
      },
      build(side, fixture) {
        const names = ['Old Dock', 'Forest Hill', 'Pine Square', 'Citrus box', 'Trail shoes', 'Spring collection', 'Stoneware', 'Night train']
        const late = Number(fixture)
        const items = names.map((name, i) => ({
          id: 'O-' + (443 + i * 17), name,
          status: (late === 1 ? i === 3 : i < late) ? 'Delayed' : 'On time'
        }))
        const summary = side === 'original' ? [`${items.length} orders, ${late || 'none'} delayed`]
          : [`${items.length} orders, `, late ? el('em', {}, late + ' delayed') : 'none delayed']
        return frame('Dispatch', summary, items.map(item => row(item, 'Track', { inline: true, label: 'Track ' + item.id })),
          'dense ' + (side === 'original' ? 'loud' : ''))
      },
      check(node, side) {
        const buttons = [...node.querySelectorAll('[data-open]')]
        const plain = 'rgb(255, 255, 255)'
        const filled = buttons.filter(button => getComputedStyle(button).backgroundColor !== plain).length
        const late = node.querySelectorAll('.row[data-late]').length
        if (side === 'original') {
          if (!late) return finding('note', 'No red buttons.', 'All 8 actions look the same.')
          return finding('note', `${filled} of ${buttons.length} buttons ${filled === 1 ? 'is' : 'are'} red.`,
            filled === 1 ? 'The exception is easy to pick out.' : 'The one ordinary button is now the exception.')
        }
        return finding('note', filled ? `${filled} buttons are filled.` : 'All 8 buttons look the same.',
          late ? `The summary and status text show ${late} delayed.` : 'The summary says none are delayed.')
      }
    },

    names: {
      title: 'Which invoice does “View” open?',
      lede: 'Without the rest of the row, six buttons called “View” are hard to tell apart. Select a name to find its matches.',
      legend: 'First two customers',
      fixtures: [['same', 'Same customer'], ['different', 'Different']],
      contract: 'Each button name includes the action and the invoice number. The visible label stays “View”.',
      authored: 'The name list is an approximation from each button’s aria-label or text. It is not the browser’s accessibility tree. All customers and invoices are invented.',
      observed: 'Using the browser’s accessibility tree, the first two button names were identical in 27 of 60 variants. Adding the action and ID made all six names distinct in those 27, with byte-identical screenshots. Row context can also identify a button. This was not an accessibility audit or a screen reader session.',
      code: {
        original: '<button>View</button>',
        repaired: '<button aria-label="View B-318">\n  View\n</button>'
      },
      build(side, fixture) {
        const items = [
          ['B-301', 'Fern Studio', 'Paid'],
          ['B-318', fixture === 'same' ? 'Fern Studio' : 'Harbor Print', 'Pending'],
          ['B-335', 'Finch Books', 'Paid'], ['B-352', 'Canvas Press', 'Overdue'],
          ['B-369', 'Loft Labs', 'Paid'], ['B-386', 'Linden Maps', 'Pending']
        ].map(([id, name, status]) => ({ id, name, status }))
        return frame('Invoices', [items.length + ' invoices'], items.map(item =>
          row(item, 'View', { tone: 'plain', label: side === 'repaired' ? 'View ' + item.id : null })))
      },
      check(node) {
        const names = inferredNames(node)
        const distinct = new Set(names).size
        return distinct === names.length
          ? finding('holds', `${names.length} buttons, ${distinct} names.`, 'Each name points to one invoice.')
          : finding('risk', `${names.length} buttons, ${distinct} name${distinct === 1 ? '' : 's'}.`, 'The name alone cannot identify an invoice.')
      },
      extra(node) {
        const buttons = [...node.querySelectorAll('[data-open]')]
        const names = inferredNames(node)
        const result = el('p', {}, 'Approximated from the DOM')
        const list = el('ul')
        names.forEach(name => {
          const pick = el('button', { type: 'button', 'aria-pressed': 'false' }, name)
          pick.addEventListener('click', () => {
            const on = pick.getAttribute('aria-pressed') !== 'true'
            let matches = 0
            list.querySelectorAll('button').forEach(other => other.setAttribute('aria-pressed', String(on && other === pick)))
            buttons.forEach((button, i) => {
              const match = on && names[i] === name
              button.toggleAttribute('data-match', match)
              if (match) matches++
            })
            result.textContent = on ? `“${name}” matches ${matches} button${matches === 1 ? '' : 's'}` : 'Approximated from the DOM'
            if (on) $('status').textContent = result.textContent
          })
          list.append(el('li', {}, pick))
        })
        return el('div', { class: 'names' }, el('h3', {}, 'Inferred button names'), list, result)
      }
    },

    position: {
      title: 'What is under the pointer when you click?',
      lede: 'Aim at Track for O-352. A refresh lengthens three labels above it. The yellow point never moves.',
      legend: 'Refresh brings',
      fixtures: [['long', 'Longer labels'], ['same', 'Same data']],
      contract: 'A refresh must keep each action in place for labels of up to 52 characters.',
      authored: 'Each list starts from the centre of its own Track button. This page then calls elementFromPoint at that fixed position and clicks whatever button it finds. The result depends on your screen and fonts. To try it yourself, rest your pointer on Track and press N.',
      observed: 'At 390 CSS pixels wide, a simulated mouse clicked the old position after the refresh. It reached another record in 27 of 60 variants, no button in 25 and the intended record in 8. Finding the button again by ID worked in all 60. These results show exposure to a moving target and are not a human error rate. In a separate repair test, asking agents to audit again fixed 0 of 28 failing attempts. One recorded failure fixed 20 and a written rule fixed 21.',
      code: {
        original: '.copy { min-height: auto }',
        repaired: '/* space for the longest label */\n.copy { min-height: var(--label-budget) }'
      },
      build(side) {
        const items = orders()
        return frame('Dispatch', ['6 orders, ', el('em', {}, '1 delayed')],
          items.map(item => row(item, 'Track', { inline: true, label: 'Track ' + item.id })),
          side === 'repaired' ? 'reserved' : '')
      },
      check(node, side, fixture) { return replay(node, side, fixture) }
    }
  }

  function inferredNames(node) {
    return [...node.querySelectorAll('[data-open]')].map(button =>
      (button.getAttribute('aria-label') || button.textContent).trim())
  }

  /* Case 4 */
  const centre = (button, box) => {
    const rect = button.getBoundingClientRect()
    return { x: rect.left + rect.width / 2 - box.left, y: rect.top + rect.height / 2 - box.top }
  }

  // elementFromPoint only sees the viewport. Bring the point into view, read it
  // and restore the scroll position before the browser paints.
  function hitAt(node, point) {
    const { scrollX, scrollY } = window
    let box = node.getBoundingClientRect()
    const y = box.top + point.y
    if (y < 1 || y > innerHeight - 1) {
      window.scrollTo(scrollX, scrollY + y - innerHeight / 2)
      box = node.getBoundingClientRect()
    }
    const found = document.elementFromPoint(box.left + point.x, box.top + point.y)
    window.scrollTo(scrollX, scrollY)
    const button = found?.closest('[data-open]')
    return button && node.contains(button) ? button : null
  }

  function replay(node, side, fixture) {
    const target = node.querySelector(`[data-open="${TARGET}"]`)
    const before = node.offsetHeight
    const point = centre(target, node.getBoundingClientRect())
    const marker = el('span', { class: 'point', 'aria-hidden': 'true' })
    marker.style.left = point.x - node.clientLeft + 'px'
    marker.style.top = point.y - node.clientTop + 'px'
    node.append(marker)
    if (state.step === 0) return finding('note', `Pointing at ${TARGET}.`, `List height ${before}\u00a0px.`)

    if (fixture === 'long') {
      node.querySelectorAll('.name').forEach((name, i) => { if (LONG[i]) name.textContent = LONG[i] })
    }
    const moved = Math.round(centre(target, node.getBoundingClientRect()).y - point.y)
    const hit = hitAt(node, point)
    const id = hit?.dataset.open
    const travel = moved ? `${TARGET} moved ${Math.abs(moved)}\u00a0px ${moved > 0 ? 'down' : 'up'}.` : `${TARGET} stayed in place.`
    if (state.step === 2) {
      marker.dataset.clicked = ''
      hit?.click()
      if (!hit) node.querySelector('.log').textContent = 'No button at this point'
      return id === TARGET ? finding('holds', `The click opened ${id}.`, travel)
        : id ? finding('risk', `The click opened ${id}.`, travel)
          : finding('risk', 'The click hit no button.', travel)
    }
    return id === TARGET ? finding('holds', `Still over ${id}.`, travel)
      : id ? finding('risk', `Now over ${id}.`, travel)
        : finding('risk', 'No button under the point.', travel)
  }

  /* State and rendering */
  const narrow = matchMedia('(max-width: 47.99rem)')
  const state = { id: '', fixture: '', view: narrow.matches ? 'original' : 'compare', step: 0 }
  let timers = []
  const stop = () => { timers.forEach(clearTimeout); timers = [] }

  function drawSides(announce = true) {
    const current = CASES[state.id]
    const focused = document.activeElement?.closest?.('#sides [data-open]')
    const focusKey = focused && [focused.closest('.side').dataset.side, focused.dataset.open]
    const sides = $('sides')
    sides.dataset.view = state.view
    const list = state.view === 'compare' ? ['original', 'repaired'] : [state.view]
    const built = list.map(side => {
      const node = current.build(side, state.fixture)
      const label = side === 'original' ? 'Original' : 'Repaired'
      node.setAttribute('role', 'group')
      node.setAttribute('aria-label', label + ' example')
      const notes = el('div', { class: 'notes' })
      return { side, node, label, notes, section: el('section', { class: 'side', 'data-side': side, 'aria-label': label }, el('h2', {}, label), node, notes) }
    })
    sides.replaceChildren(...built.map(item => item.section))
    const results = built.map(({ side, node, notes, label }) => {
      const result = current.check(node, side, state.fixture)
      notes.append(el('p', { class: 'finding', 'data-tone': result.tone }, el('strong', {}, result.title), ' ' + result.text))
      if (current.extra) notes.append(current.extra(node))
      notes.append(el('pre', {}, el('code', { translate: 'no' }, current.code[side])))
      return `${label}: ${result.title} ${result.text}`
    })
    if (focusKey) sides.querySelector(`[data-side="${focusKey[0]}"] [data-open="${focusKey[1]}"]`)?.focus({ preventScroll: true })
    if (state.id === 'position') drawSteps()
    if (announce) $('status').textContent = results.join(' ')
  }

  function drawSteps() {
    ;[...$('steps').children].forEach((item, i) => {
      item.classList.toggle('done', i <= state.step)
      if (i === state.step) item.setAttribute('aria-current', 'step')
      else item.removeAttribute('aria-current')
    })
    $('next').textContent = ['Refresh the data', 'Click the point', 'Start again'][state.step]
  }

  function drawCase() {
    const current = CASES[state.id]
    document.title = current.title + ' · UI Contract Lab'
    $('question').textContent = current.title
    for (const key of ['lede', 'contract', 'authored', 'observed']) $(key).textContent = current[key]
    $('fixture-legend').textContent = current.legend
    $('replay').hidden = state.id !== 'position'
    $('fixtures').replaceChildren(...current.fixtures.map(([value, text]) =>
      el('label', {}, el('input', { type: 'radio', name: 'fixture', value }), el('span', {}, text))))
    document.querySelectorAll('[data-case]').forEach(link => {
      if (link.dataset.case === state.id) link.setAttribute('aria-current', 'page')
      else link.removeAttribute('aria-current')
    })
  }

  function syncControls() {
    for (const [name, value] of [['fixture', state.fixture], ['view', state.view]]) {
      document.querySelectorAll(`input[name="${name}"]`).forEach(input => { input.checked = input.value === value })
    }
  }

  function save() {
    history.replaceState(null, '', `#${state.id}/${state.fixture}/${state.view}`)
  }

  function change(patch) {
    stop()
    Object.assign(state, patch)
    if ('fixture' in patch) state.step = 0
    syncControls()
    drawSides()
    save()
  }

  function readHash() {
    const [id, fixture, view] = location.hash.slice(1).split('/')
    if (id === 'main') return
    stop()
    const changed = !state.id || id !== state.id
    state.id = Object.hasOwn(CASES, id) ? id : 'severity'
    const options = CASES[state.id].fixtures.map(([key]) => key)
    state.fixture = options.includes(fixture) ? fixture : options[0]
    if (['original', 'repaired', 'compare'].includes(view)) state.view = view
    state.step = 0
    if (changed) drawCase()
    syncControls()
    drawSides()
    save()
  }

  function setStep(step) { state.step = step; drawSides() }
  function advance() { stop(); setStep((state.step + 1) % 3) }
  function play() {
    stop()
    setStep(0)
    timers = [setTimeout(setStep, 1200, 1), setTimeout(setStep, 2800, 2)]
  }
  function toggleStage() {
    const on = document.documentElement.classList.toggle('stage')
    $('stage').setAttribute('aria-pressed', String(on))
    drawSides(false)
  }

  $('fixtures').addEventListener('change', event => change({ fixture: event.target.value }))
  $('views').addEventListener('change', event => change({ view: event.target.value }))
  $('next').addEventListener('click', advance)
  $('play').addEventListener('click', play)
  $('reset').addEventListener('click', () => { stop(); setStep(0) })
  $('stage').addEventListener('click', toggleStage)
  $('skip').addEventListener('click', event => { event.preventDefault(); $('main').focus(); $('main').scrollIntoView() })
  addEventListener('hashchange', () => {
    if (location.hash !== `#${state.id}/${state.fixture}/${state.view}`) readHash()
  })

  let width = innerWidth
  addEventListener('resize', () => {
    // Mobile browser bars change the height while scrolling. The list only depends on width.
    const stage = document.documentElement.classList.contains('stage')
    if (state.id === 'position' && (innerWidth !== width || stage)) drawSides(false)
    width = innerWidth
  })

  addEventListener('keydown', event => {
    if (!$('keys-on').checked || event.repeat || event.metaKey || event.ctrlKey || event.altKey) return
    const key = event.key.toLowerCase()
    const views = { o: 'original', r: 'repaired', b: 'compare' }
    const ids = Object.keys(CASES)
    if (ids[key - 1]) {
      location.hash = ids[key - 1]
      readHash() // hashchange is asynchronous and the next key may arrive first
    }
    else if (views[key]) change({ view: views[key] })
    else if (key === 'n' && state.id === 'position') advance()
    else if (key === 'n') {
      const options = CASES[state.id].fixtures.map(([value]) => value)
      change({ fixture: options[(options.indexOf(state.fixture) + 1) % options.length] })
    } else if (key === 'p' && state.id === 'position') play()
    else if (key === 's' && innerWidth >= 960) toggleStage()
    else return
    event.preventDefault()
  })

  readHash()
})()
