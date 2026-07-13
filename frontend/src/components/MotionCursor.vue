<template>
  <div v-if="enabled" class="motion-cursor" :class="{ 'is-hovering': isHovering, 'is-pressed': isPressed }">
    <div class="cursor-core" :style="coreStyle"></div>
    <div class="cursor-halo" :style="haloStyle"></div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const enabled = ref(false)
const isHovering = ref(false)
const isPressed = ref(false)

const pointer = { x: 0, y: 0 }
const halo = { x: 0, y: 0 }
let rafId = 0
let observer = null

const magneticSelector = [
  '.el-button',
  '.el-menu-item',
  '.el-sub-menu__title',
  '.panel',
  '.stat-card',
  '.login-card',
  '.el-card',
  '.chart-wrap',
].join(', ')

const hoverSelector = [
  'button',
  'a',
  'input',
  'textarea',
  '.el-button',
  '.el-menu-item',
  '.el-sub-menu__title',
  '.el-input__wrapper',
  '.el-select__wrapper',
  '.el-card',
  '.panel',
  '.stat-card',
  '[role="button"]',
].join(', ')

const coreStyle = computed(() => ({
  transform: `translate3d(${pointer.x}px, ${pointer.y}px, 0) translate(-50%, -50%)`,
}))

const haloStyle = computed(() => ({
  transform: `translate3d(${halo.x}px, ${halo.y}px, 0) translate(-50%, -50%)`,
}))

const setPointerVars = (x, y) => {
  document.documentElement.style.setProperty('--cursor-x', `${x}px`)
  document.documentElement.style.setProperty('--cursor-y', `${y}px`)
}

const bindMagneticTargets = (root = document) => {
  root.querySelectorAll(magneticSelector).forEach((node) => {
    if (node.dataset.magneticBound === 'true') return
    node.dataset.magneticBound = 'true'
    node.setAttribute('data-magnetic', '')
    node.addEventListener('pointermove', handleMagneticMove)
    node.addEventListener('pointerleave', resetMagnetic)
    node.addEventListener('blur', resetMagnetic, true)
  })
}

const handleMagneticMove = (event) => {
  const el = event.currentTarget
  if (!enabled.value) return
  const rect = el.getBoundingClientRect()
  const offsetX = event.clientX - rect.left - rect.width / 2
  const offsetY = event.clientY - rect.top - rect.height / 2
  const moveX = Math.max(-8, Math.min(8, offsetX * 0.08))
  const moveY = Math.max(-8, Math.min(8, offsetY * 0.08))
  el.style.transform = `translate3d(${moveX}px, ${moveY}px, 0)`
  el.classList.add('is-magnetic-active')
}

const resetMagnetic = (event) => {
  const el = event.currentTarget
  el.style.transform = ''
  el.classList.remove('is-magnetic-active')
}

const animateHalo = () => {
  halo.x += (pointer.x - halo.x) * 0.18
  halo.y += (pointer.y - halo.y) * 0.18
  rafId = requestAnimationFrame(animateHalo)
}

const handlePointerMove = (event) => {
  pointer.x = event.clientX
  pointer.y = event.clientY
  if (!halo.x && !halo.y) {
    halo.x = event.clientX
    halo.y = event.clientY
  }
  setPointerVars(event.clientX, event.clientY)
  const hoverTarget = event.target.closest(hoverSelector)
  isHovering.value = Boolean(hoverTarget)
}

const handlePointerDown = () => {
  isPressed.value = true
}

const handlePointerUp = () => {
  isPressed.value = false
}

onMounted(() => {
  const media = window.matchMedia('(pointer: fine)')
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
  enabled.value = media.matches && !reduceMotion.matches
  if (!enabled.value) return

  bindMagneticTargets()
  observer = new MutationObserver((mutations) => {
    mutations.forEach((mutation) => {
      mutation.addedNodes.forEach((node) => {
        if (node.nodeType === 1) bindMagneticTargets(node)
      })
    })
  })
  observer.observe(document.body, { childList: true, subtree: true })
  window.addEventListener('pointermove', handlePointerMove, { passive: true })
  window.addEventListener('pointerdown', handlePointerDown, { passive: true })
  window.addEventListener('pointerup', handlePointerUp, { passive: true })
  rafId = requestAnimationFrame(animateHalo)
})

onBeforeUnmount(() => {
  window.removeEventListener('pointermove', handlePointerMove)
  window.removeEventListener('pointerdown', handlePointerDown)
  window.removeEventListener('pointerup', handlePointerUp)
  if (observer) observer.disconnect()
  if (rafId) cancelAnimationFrame(rafId)
})
</script>

<style scoped>
.motion-cursor {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 9999;
}

.cursor-core,
.cursor-halo {
  position: absolute;
  top: 0;
  left: 0;
  border-radius: 50%;
}

.cursor-core {
  width: 12px;
  height: 12px;
  background: linear-gradient(135deg, #1f78ff, #00c6a3);
  box-shadow: 0 0 18px rgba(31, 120, 255, 0.32);
  transition: transform 120ms ease, opacity 120ms ease;
}

.cursor-halo {
  width: 42px;
  height: 42px;
  border: 1px solid rgba(31, 120, 255, 0.28);
  background: radial-gradient(circle, rgba(31, 120, 255, 0.16) 0%, rgba(31, 120, 255, 0.02) 70%, transparent 100%);
  backdrop-filter: blur(6px);
  transition: width 180ms ease, height 180ms ease, border-color 180ms ease, background 180ms ease;
}

.is-hovering .cursor-core {
  transform: scale(1.3);
}

.is-hovering .cursor-halo {
  width: 58px;
  height: 58px;
  border-color: rgba(0, 198, 163, 0.42);
  background: radial-gradient(circle, rgba(0, 198, 163, 0.18) 0%, rgba(31, 120, 255, 0.05) 68%, transparent 100%);
}

.is-pressed .cursor-core {
  transform: scale(0.84);
}

.is-pressed .cursor-halo {
  width: 34px;
  height: 34px;
}

@media (pointer: coarse), (prefers-reduced-motion: reduce) {
  .motion-cursor {
    display: none;
  }
}
</style>
