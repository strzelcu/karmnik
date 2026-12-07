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
  const stage = viewer.querySelector('.viewer-stage')
  const navigation = viewer.querySelector('.viewer-navigation')
  const position = viewer.querySelector('.viewer-position')
  let activeIndex = 0
  let swipeStart

  navigation.hidden = recordings.length < 2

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

  stage.addEventListener('pointerdown', (event) => {
    // Leave the bottom edge of the player to the native controls.
    if (
      navigation.hidden || event.pointerType !== 'touch' || !event.isPrimary ||
      event.clientY >= stage.getBoundingClientRect().bottom - 56
    ) return
    swipeStart = { id: event.pointerId, x: event.clientX, y: event.clientY }
  })

  stage.addEventListener('pointerup', (event) => {
    if (event.pointerId !== swipeStart?.id) return
    const x = event.clientX - swipeStart.x
    const y = event.clientY - swipeStart.y
    swipeStart = undefined
    if (Math.abs(x) >= 48 && Math.abs(x) > 1.4 * Math.abs(y)) {
      moveRecording(x < 0 ? 1 : -1)
    }
  })

  stage.addEventListener('pointercancel', () => { swipeStart = undefined })

  viewer.addEventListener('close', () => {
    if (viewer.open) return
    swipeStart = undefined
    video.pause()
    video.removeAttribute('src')
    video.removeAttribute('poster')
    video.load()
  })
}
