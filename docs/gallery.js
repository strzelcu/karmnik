const viewer = document.querySelector('#viewer')

if (typeof viewer.showModal === 'function') {
  const recordings = Array.from(document.querySelectorAll('.recording'), (card) => ({
    link: card.querySelector('.recording-open'),
    poster: card.querySelector('img'),
    date: card.querySelector('time'),
    title: card.querySelector('h2').textContent.trim(),
  }))

  const video = viewer.querySelector('video')
  const title = viewer.querySelector('#viewer-title')
  const date = viewer.querySelector('.viewer-date')
  const gestureArea = viewer.querySelector('.viewer-gesture-area')
  const gestureHint = viewer.querySelector('.viewer-gesture-hint')
  const navigation = viewer.querySelector('.viewer-navigation')
  const position = viewer.querySelector('.viewer-position')
  const seekStep = 5
  let activeIndex = 0
  let gestureStart

  navigation.hidden = recordings.length < 2
  gestureHint.textContent = navigation.hidden
    ? `Przesuń w bok po obrazie, aby przewinąć film o ${seekStep} s.`
    : 'Przesuń w bok po obrazie, aby zmienić nagranie.'

  function showRecording(index, play) {
    const recording = recordings[index]
    activeIndex = index
    title.textContent = recording.title
    date.textContent = recording.date.textContent
    position.textContent = `${index + 1} / ${recordings.length}`

    video.pause()
    video.poster = recording.poster.currentSrc || recording.poster.src
    video.src = recording.link.href

    if (!viewer.open) viewer.showModal()
    if (play) video.play().catch(() => {})
  }

  function moveRecording(offset) {
    if (navigation.hidden) return
    const index = (activeIndex + offset + recordings.length) % recordings.length
    showRecording(index, !video.paused)
  }

  recordings.forEach(({ link }, index) => {
    link.setAttribute('aria-haspopup', 'dialog')
    link.addEventListener('click', (event) => {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
      event.preventDefault()
      showRecording(index, true)
    })
  })

  viewer.querySelector('.viewer-previous').addEventListener('click', () => moveRecording(-1))
  viewer.querySelector('.viewer-next').addEventListener('click', () => moveRecording(1))

  viewer.addEventListener('keydown', (event) => {
    // Keep the browser's seek shortcuts when a native video control has focus.
    if (navigation.hidden || event.target === video || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault()
      moveRecording(event.key === 'ArrowLeft' ? -1 : 1)
    }
  })

  gestureArea.addEventListener('pointerdown', (event) => {
    if (!event.isPrimary || event.button !== 0) return
    gestureStart = { id: event.pointerId, x: event.clientX, y: event.clientY }
    gestureArea.setPointerCapture(event.pointerId)
  })

  gestureArea.addEventListener('pointerup', (event) => {
    if (event.pointerId !== gestureStart?.id) return
    const x = event.clientX - gestureStart.x
    const y = event.clientY - gestureStart.y
    gestureStart = undefined

    if (Math.abs(x) >= 40 && Math.abs(x) > 1.4 * Math.abs(y)) {
      const direction = x < 0 ? 1 : -1
      if (navigation.hidden) {
        const end = Number.isFinite(video.duration) ? video.duration : Infinity
        video.currentTime = Math.max(0, Math.min(end, video.currentTime + direction * seekStep))
      } else {
        moveRecording(direction)
      }
    } else if (Math.abs(x) < 10 && Math.abs(y) < 10) {
      if (video.paused) {
        if (video.currentTime >= video.duration) video.currentTime = 0
        video.play().catch(() => {})
      } else {
        video.pause()
      }
    }
  })

  gestureArea.addEventListener('lostpointercapture', (event) => {
    if (event.pointerId === gestureStart?.id) gestureStart = undefined
  })

  viewer.addEventListener('close', () => {
    if (viewer.open) return
    gestureStart = undefined
    video.pause()
    video.removeAttribute('src')
    video.removeAttribute('poster')
    video.load()
  })
}
