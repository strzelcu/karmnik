const viewer = document.querySelector('#viewer')

if (typeof viewer.showModal === 'function') {
  const archive = document.querySelector('.archive')
  const cards = Array.from(archive.querySelectorAll('.recording'))
  const recordings = cards.map((card) => {
    const link = card.querySelector('.recording-open')
    const number = Number(link.id)
    return {
      card,
      link,
      number: Number.isSafeInteger(number) && number > 0 ? number : 0,
      numberLink: card.querySelector('.recording-number'),
      copyButton: card.querySelector('.recording-copy'),
      copyStatus: card.querySelector('.recording-copy-status'),
      poster: card.querySelector('img'),
      date: card.querySelector('time'),
      title: card.querySelector('h2').textContent.trim(),
      species: Array.from(card.querySelectorAll('.species-tag'), (tag) => tag.dataset.species),
    }
  }).sort((first, second) => second.number - first.number)

  if (recordings.some(({ card }, index) => card !== cards[index])) {
    archive.append(...recordings.map(({ card }) => card))
  }

  const speciesFilter = archive.querySelector('.species-filter')
  const filterOptions = speciesFilter.querySelector('.species-filter-options')
  const filterStatus = speciesFilter.querySelector('.species-filter-status')
  const cardTags = Array.from(archive.querySelectorAll('.recording-tags .species-tag'))
  const speciesNames = new Map(cardTags.map((tag) => [tag.dataset.species, tag.textContent.trim()]))
  const sortedSpecies = [...speciesNames].sort((first, second) => first[1].localeCompare(second[1], 'pl'))

  for (const [species, name] of sortedSpecies) {
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'species-tag'
    button.dataset.species = species
    button.textContent = name
    filterOptions.append(button)
  }

  const filterButtons = new Map(Array.from(filterOptions.children, (button) => [button.dataset.species, button]))
  const speciesButtons = [...filterButtons.values(), ...cardTags]
  const video = viewer.querySelector('video')
  const title = viewer.querySelector('#viewer-title')
  const date = viewer.querySelector('.viewer-date')
  const stage = viewer.querySelector('.viewer-stage')
  const controls = viewer.querySelector('.viewer-controls')
  const playButton = viewer.querySelector('.viewer-play')
  const soundButton = viewer.querySelector('.viewer-sound')
  const fullscreenButton = viewer.querySelector('.viewer-fullscreen')
  const seek = viewer.querySelector('.viewer-seek')
  const time = viewer.querySelector('.viewer-time')
  const navigation = viewer.querySelector('.viewer-navigation')
  const position = viewer.querySelector('.viewer-position')
  const swipeHint = viewer.querySelector('.viewer-swipe-hint')
  let visibleRecordings = recordings
  let activeRecording
  let gestureStart
  let fullscreenTouch
  let controlsTimer

  function filterRecordings(species) {
    visibleRecordings = []
    for (const recording of recordings) {
      const matches = species === '' || recording.species.includes(species)
      recording.card.hidden = !matches
      if (matches) visibleRecordings.push(recording)
    }
    for (const button of speciesButtons) {
      button.setAttribute('aria-pressed', String(button.dataset.species === species))
    }
    filterStatus.textContent = species === ''
      ? `${recordings.length} filmów w galerii.`
      : `Pokazano ${visibleRecordings.length} z ${recordings.length} filmów.`
    navigation.hidden = visibleRecordings.length < 2
    swipeHint.hidden = navigation.hidden
  }

  archive.addEventListener('click', (event) => {
    const tag = event.target.closest('.species-tag')
    if (!tag) return
    const { species } = tag.dataset
    filterRecordings(species)
    if (filterOptions.contains(tag)) return
    filterButtons.get(species).focus({ preventScroll: true })
    speciesFilter.scrollIntoView({ block: 'start' })
  })

  filterRecordings('')
  speciesFilter.hidden = false
  for (const group of archive.querySelectorAll('.recording-tags')) group.hidden = false

  function hideControls() {
    if (controls.contains(document.activeElement)) stage.focus({ preventScroll: true })
    controls.hidden = true
    clearTimeout(controlsTimer)
  }

  function showControls() {
    if (!viewer.open) return
    controls.hidden = false
    clearTimeout(controlsTimer)
    if (!video.paused && video.readyState >= HTMLMediaElement.HAVE_FUTURE_DATA) {
      controlsTimer = setTimeout(() => {
        if (!controls.querySelector(':focus-visible')) hideControls()
      }, 2400)
    }
  }

  function updatePlayback() {
    playButton.textContent = video.paused ? 'Odtwórz' : 'Pauza'
    showControls()
  }

  function togglePlayback() {
    if (video.paused) {
      if (video.currentTime >= video.duration) video.currentTime = 0
      video.play().catch(() => {})
    } else {
      video.pause()
    }
  }

  function formatTime(seconds) {
    const total = Math.floor(seconds)
    return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`
  }

  function updateProgress() {
    const duration = Number.isFinite(video.duration) ? video.duration : 0
    seek.disabled = duration === 0
    seek.max = duration
    seek.value = video.currentTime
    const currentTime = formatTime(video.currentTime)
    const endTime = formatTime(duration)
    seek.setAttribute('aria-valuetext', `${currentTime} z ${endTime}`)
    time.textContent = `${currentTime} / ${endTime}`
  }

  function updateFullscreen() {
    const nativeFullscreen = document.fullscreenElement === stage
    if (nativeFullscreen) viewer.classList.remove('viewer-expanded')
    const expanded = nativeFullscreen || viewer.classList.contains('viewer-expanded')
    fullscreenButton.textContent = expanded ? 'Wyjdź' : 'Pełny ekran'
    fullscreenButton.setAttribute('aria-label', expanded ? 'Wyjdź z pełnego ekranu' : 'Pełny ekran')
    showControls()
  }

  function expandViewer() {
    if (!viewer.open || document.fullscreenElement === stage) return
    viewer.classList.add('viewer-expanded')
    updateFullscreen()
  }

  function toggleFullscreen() {
    if (document.fullscreenElement === stage) {
      document.exitFullscreen().catch(() => {})
    } else if (viewer.classList.contains('viewer-expanded')) {
      viewer.classList.remove('viewer-expanded')
      updateFullscreen()
    } else if (document.fullscreenEnabled && stage.requestFullscreen) {
      stage.requestFullscreen().catch(expandViewer)
    } else if (video.webkitSupportsFullscreen && video.webkitEnterFullscreen) {
      // On iPhone the video enters the system player, including its controls.
      video.controls = true
      try {
        video.webkitEnterFullscreen()
      } catch {
        video.controls = false
        expandViewer()
      }
    } else {
      expandViewer()
    }
  }

  function showRecording(recording, play) {
    activeRecording = recording
    title.textContent = recording.numberLink
      ? `${recording.numberLink.textContent.trim()} ${recording.title}`
      : recording.title
    date.textContent = recording.date.textContent
    position.textContent = `${visibleRecordings.indexOf(recording) + 1} / ${visibleRecordings.length}`

    video.pause()
    video.poster = recording.poster.currentSrc || recording.poster.src
    video.src = recording.link.href

    if (!viewer.open) viewer.showModal()
    updateProgress()
    updatePlayback()
    if (play) video.play().catch(() => {})
  }

  function moveRecording(offset) {
    if (navigation.hidden) return
    const activeIndex = visibleRecordings.indexOf(activeRecording)
    const count = visibleRecordings.length
    const index = (activeIndex + offset + count) % count
    showRecording(visibleRecordings[index], !video.paused)
  }

  function showLinkedRecording() {
    const recording = recordings.find(({ numberLink }) => numberLink?.hash === location.hash)
    if (!recording) {
      if (viewer.open) viewer.close()
      return
    }
    if (recording.card.hidden) filterRecordings('')
    if (!viewer.open || recording !== activeRecording) showRecording(recording, true)
  }

  for (const recording of recordings) {
    const { link, numberLink, copyButton, copyStatus } = recording
    for (const trigger of [link, numberLink].filter(Boolean)) {
      trigger.setAttribute('aria-haspopup', 'dialog')
      trigger.addEventListener('click', (event) => {
        if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
        event.preventDefault()
        if (trigger === numberLink && location.hash !== numberLink.hash) {
          history.pushState(null, '', numberLink.href)
        }
        showRecording(recording, true)
      })
    }

    if (!numberLink || !copyButton || !copyStatus) continue
    copyButton.setAttribute('aria-label', `Kopiuj link do filmu ${numberLink.textContent.trim()}`)
    copyButton.hidden = false
    copyButton.addEventListener('click', async () => {
      copyStatus.textContent = ''
      try {
        await navigator.clipboard.writeText(numberLink.href)
        copyStatus.textContent = 'Skopiowano link.'
      } catch {
        window.prompt('Skopiuj link do filmu', numberLink.href)
      }
    })
  }

  viewer.querySelector('.viewer-previous').addEventListener('click', () => moveRecording(-1))
  viewer.querySelector('.viewer-next').addEventListener('click', () => moveRecording(1))

  viewer.addEventListener('keydown', (event) => {
    // Let the timeline handle its own arrow keys.
    if (navigation.hidden || event.target === seek || event.target === video ||
      event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault()
      moveRecording(event.key === 'ArrowLeft' ? -1 : 1)
    }
  })

  stage.addEventListener('focusin', (event) => {
    if (!gestureStart || event.target !== stage) showControls()
  })
  stage.addEventListener('pointermove', (event) => {
    if (event.pointerType === 'mouse' && !gestureStart) showControls()
  })
  stage.addEventListener('keydown', (event) => {
    if (controls.hidden) showControls()
    if (event.key === ' ' && event.target === stage) {
      event.preventDefault()
      togglePlayback()
    }
  })

  video.addEventListener('pointerdown', (event) => {
    if (!event.isPrimary || event.button !== 0) return
    gestureStart = { id: event.pointerId, x: event.clientX, y: event.clientY }
    video.setPointerCapture(event.pointerId)
  })

  video.addEventListener('pointerup', (event) => {
    if (event.pointerId !== gestureStart?.id) return
    const x = event.clientX - gestureStart.x
    const y = event.clientY - gestureStart.y
    gestureStart = undefined

    if (!navigation.hidden && Math.abs(x) >= 40 && Math.abs(x) > 1.4 * Math.abs(y)) {
      moveRecording(x < 0 ? 1 : -1)
    } else if (Math.abs(x) < 10 && Math.abs(y) < 10) {
      if (controls.hidden) showControls()
      else hideControls()
    }
  })

  video.addEventListener('lostpointercapture', (event) => {
    if (event.pointerId === gestureStart?.id) gestureStart = undefined
  })

  playButton.addEventListener('click', togglePlayback)
  soundButton.addEventListener('click', () => {
    video.muted = !video.muted
    showControls()
  })
  seek.addEventListener('input', () => {
    video.currentTime = seek.valueAsNumber
    showControls()
  })
  fullscreenButton.addEventListener('click', toggleFullscreen)
  // Some mobile browsers suppress a synthesized click immediately after a swipe.
  fullscreenButton.addEventListener('touchstart', (event) => {
    fullscreenTouch = event.touches.length === 1 ? event.changedTouches[0] : undefined
  }, { passive: true })
  fullscreenButton.addEventListener('touchend', (event) => {
    const start = fullscreenTouch
    const end = event.changedTouches[0]
    fullscreenTouch = undefined
    if (!start || start.identifier !== end.identifier ||
      Math.hypot(start.clientX - end.clientX, start.clientY - end.clientY) >= 10 ||
      !event.cancelable) return

    event.preventDefault()
    toggleFullscreen()
  }, { passive: false })
  fullscreenButton.addEventListener('touchcancel', () => { fullscreenTouch = undefined })

  document.addEventListener('fullscreenchange', updateFullscreen)
  video.addEventListener('webkitendfullscreen', () => {
    video.controls = false
    showControls()
  })
  for (const event of ['play', 'playing', 'pause']) video.addEventListener(event, updatePlayback)
  video.addEventListener('ended', () => {
    const next = visibleRecordings[visibleRecordings.indexOf(activeRecording) + 1]
    if (viewer.open && video.ended && next) {
      showRecording(next, true)
    } else {
      updatePlayback()
    }
  })
  for (const event of ['durationchange', 'timeupdate']) video.addEventListener(event, updateProgress)
  video.addEventListener('volumechange', () => {
    soundButton.textContent = video.muted ? 'Włącz dźwięk' : 'Wycisz'
  })

  viewer.addEventListener('cancel', (event) => {
    if (document.fullscreenElement === stage || viewer.classList.contains('viewer-expanded')) {
      event.preventDefault()
      toggleFullscreen()
    }
  })

  viewer.addEventListener('close', () => {
    if (viewer.open) return
    gestureStart = undefined
    fullscreenTouch = undefined
    clearTimeout(controlsTimer)
    if (document.fullscreenElement === stage) document.exitFullscreen().catch(() => {})
    viewer.classList.remove('viewer-expanded')
    updateFullscreen()
    video.pause()
    video.controls = false
    video.removeAttribute('src')
    video.removeAttribute('poster')
    video.load()
  })

  window.addEventListener('hashchange', showLinkedRecording)
  showLinkedRecording()
}
