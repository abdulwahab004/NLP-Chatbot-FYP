// Menu data
const menuItems = [
  {
    id: 1,
    name: "Biryani",
    category: "Rice",
    price: 350,
    desc: "Long grain basmati rice with tender chicken, cooked in traditional spices.",
    tags: ["Best seller", "Single plate"],
  },
  {
    id: 2,
    name: "Fajita Pizza",
    category: "Pizza",
    price: 1450,
    desc: "Wood-fired thin crust topped with Fajita chicken.",
    tags: ["Sharing", "Crispy crust"],
  },
  {
    id: 3,
    name: "Zinger Burger",
    category: "Burger",
    price: 420,
    desc: "Crispy fried chicken fillet with lettuce, cheese and house special sauce.",
    tags: ["Crispy", "On-the-go"],
  },
  {
    id: 4,
    name: "French Fries",
    category: "Snacks",
    price: 380,
    desc: "French fries topped with cheese sauce, jalapeños and garlic mayo.",
    tags: ["Sharing", "Snack"],
  },
  {
    id: 5,
    name: "Murg Karahi",
    category: "Karahi",
    price: 1850,
    desc: "Desi style chicken karahi with tomato gravy, served with fresh coriander.",
    tags: ["Family", "Spicy"],
  },
  {
    id: 6,
    name: "Ice Cream Shake",
    category: "Drinks",
    price: 280,
    desc: "Fresh shake blended with milk and ice cream.",
    tags: ["Sweet", "Chilled"],
  },
  {
    id: 7,
    name: "Ice Cream",
    category: "Dessert",
    price: 220,
    desc: "Rich ice cream scoop, perfect after a heavy dinner.",
    tags: ["Dessert", "Kids favourite"],
  },
  {
    id: 8,
    name: "Masala Maccoroni",
    category: "Pasta",
    price: 540,
    desc: "A comforting, spiced macaroni tossed in a rich tomato-onion gravy.",
    tags: ["Mild", "Comfort food"],
  },
]

// Map categories to images (fallback to a general image)
function getImageForItem(item) {
  // Special-case by item *name* for items where we have specific images
  const name = (item && item.name) ? item.name.trim().toLowerCase() : ''
  if (name === 'ice cream shake') return 'images/Ice Cream Shake.jpg'
  if (name === 'ice cream') return 'images/Ice Cream.jpg'

  const map = {
    Pizza: 'images/Fajita Pizza.jpg',
    Burger: 'images/Zinger Burger.jpg',
    Dessert: 'images/Desserts.jpg',
    Drinks: 'images/Drinks.jpg',
    Rice: 'images/Biryani.jpg',
    Snacks: 'images/French Fries.jpg',
    Karahi: 'images/Murg Karahi.webp',
    Pasta: 'images/Masala Maccoroni.jpg',
  }
  return map[item.category] || 'images/Burgers.jpg'
}

// Map tag names to emoji icons for visual bullets
function getIconForTag(tag) {
  const map = {
    'Best seller': '⭐',
    'Single plate': '🍽️',
    Sharing: '🍕',
    Crispy: '🍟',
    'On-the-go': '🚀',
    Sweet: '🍓',
    Chilled: '🥤',
    Dessert: '🍨',
    'Kids favourite': '🧒',
    Mild: '🌿',
    'Comfort food': '🍝',
  }
  return map[tag] || '🍽️'
}

// Cart state
const cart = new Map()
let currentUser = null
let userOrders = {}
// Backend API base (change if your backend runs on a different host/port)
const API_BASE = 'http://localhost:5000'

// DOM Elements
const menuGrid = document.getElementById("menuGrid")
const cartItemsList = document.getElementById("cartItems")
const cartTotalSpan = document.getElementById("cartTotal")
const cartPanel = document.getElementById("cartPanel")
const viewCartBtnInline = document.getElementById("viewCartBtnInline")
const viewCartBtn = document.getElementById("viewCartBtn")
const checkoutBtn = document.getElementById("checkoutBtn")
const loginBtn = document.getElementById("loginBtn")
const userProfile = document.getElementById("userProfile")
const userName = document.getElementById("userName")
const viewOrdersBtn = document.getElementById("viewOrdersBtn")
const logoutBtn = document.getElementById("logoutBtn")
const ordersPage = document.getElementById("ordersPage")
const menuSection = document.querySelector(".menu-section")
const cartSection = document.querySelector(".layout-with-cart")
const heroSection = document.querySelector(".hero")
const ordersList = document.getElementById("ordersList")
const backToMenuBtn = document.getElementById("backToMenuBtn")

// Initialize app
function init() {
  loadUserFromStorage()
  loadCartFromStorage()
  renderMenu()
  renderCart()
  setupEventListeners()
}

// Load user from localStorage
function loadUserFromStorage() {
  const stored = localStorage.getItem("currentUser")
  if (stored) {
    currentUser = JSON.parse(stored)
    updateUIForLoggedIn()
  }

  const storedOrders = localStorage.getItem("userOrders")
  if (storedOrders) {
    userOrders = JSON.parse(storedOrders)
  }
}

// Render menu items
function renderMenu() {
  if (!menuGrid) return

  menuGrid.innerHTML = ""
  menuItems.forEach((item) => {
    const card = document.createElement("article")
    card.className = "menu-card"
    const imageSrc = getImageForItem(item)
    card.innerHTML = `
      <img src="${imageSrc}" alt="${item.name}" class="menu-card-img">
      <header class="menu-card-header">
        <div class="menu-name">${item.name}</div>
      </header>
      <p class="menu-desc">${item.desc}</p>
      <ul class="menu-bullets">
        ${item.tags
          .map(
            (tag) => `<li><span class="tag-ico">${getIconForTag(tag)}</span><span class="tag-text">${tag}</span></li>`
          )
          .join("")}
      </ul>
      <div class="menu-card-actions">
        <button type="button" class="btn-add" data-id="${item.id}">Add to cart</button>
        <button type="button" class="btn-price" disabled>PKR ${item.price}</button>
      </div>
    `
    menuGrid.appendChild(card)
  })
}

// Add item to cart
function addToCart(id) {
  const item = menuItems.find((m) => m.id === id)
  if (!item) return

  const existing = cart.get(id)
  if (existing) {
    existing.qty += 1
  } else {
    cart.set(id, { item, qty: 1 })
  }
  saveCartToStorage()
  renderCart()
}

// Render cart
function renderCart() {
  if (!cartItemsList || !cartTotalSpan) return

  cartItemsList.innerHTML = ""
  let total = 0

  if (cart.size === 0) {
    const li = document.createElement("li")
    li.className = "cart-item"
    li.textContent = "No items yet. Add some tasty food from the menu."
    cartItemsList.appendChild(li)
    cartTotalSpan.textContent = "PKR 0"
    if (cartPanel) cartPanel.style.display = 'none'
    return
  }

  // Show cart panel when there are items
  if (cartPanel) cartPanel.style.display = 'block'

  for (const [id, { item, qty }] of cart.entries()) {
    const li = document.createElement("li")
    li.className = "cart-item"
    li.innerHTML = `${item.name} <span class="cart-item-qty">x${qty}</span>`
    cartItemsList.appendChild(li)
    total += item.price * qty
  }

  cartTotalSpan.textContent = `PKR ${total}`
}

// Checkout
function handleCheckout() {
  if (cart.size === 0) {
    alert("Your cart is empty. Please add some dishes first.")
    return
  }

  if (!currentUser) {
    alert("Need to login to place your order.")
    window.location.href = "login.html"
    return
  }

  let summary = "Order placed successfully! ✅\n\n"
  let total = 0
  const orderItems = []

  for (const { item, qty } of cart.values()) {
    summary += `• ${item.name} x${qty} = PKR ${item.price * qty}\n`
    orderItems.push({ name: item.name, qty, price: item.price })
    total += item.price * qty
  }

  summary += `\nTotal: PKR ${total}`

  // Prepare payload for backend
  const payload = {
    user_email: currentUser.email,
    items: orderItems.map(i => ({ name: i.name, qty: i.qty, price: i.price })),
    location: '',
    status: 'Pending'
  }

  // Try to POST to backend; fall back to localStorage if network fails
  fetch(`${API_BASE}/auth/checkout`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
    .then(async (res) => {
      if (!res.ok) throw new Error('Server returned ' + res.status)
      const data = await res.json()
      const serverOrderId = data.order_id || data.orderId || Date.now()

      // Save into local userOrders as well for UI
      if (!userOrders[currentUser.email]) userOrders[currentUser.email] = []
      userOrders[currentUser.email].push({
        id: serverOrderId,
        items: orderItems,
        total,
        date: new Date().toLocaleDateString(),
        status: 'Processing'
      })
      saveOrdersToStorage()

      alert(`${summary}\n\nOrder confirmed. Order ID: ${serverOrderId}`)
      cart.clear()
      localStorage.removeItem('cart')
      renderCart()
    })
    .catch((err) => {
      console.warn('Checkout API failed, falling back to local-only order:', err)

      // Fallback: save locally so user still sees the order
      const orderId = Date.now()
      if (!userOrders[currentUser.email]) {
        userOrders[currentUser.email] = []
      }
      userOrders[currentUser.email].push({
        id: orderId,
        items: orderItems,
        total,
        date: new Date().toLocaleDateString(),
        status: 'Processing',
      })
      saveOrdersToStorage()
      alert(summary + '\n\n(Offline) Order saved locally. You may retry sending it later.')
      cart.clear()
      localStorage.removeItem('cart')
      renderCart()
    })
}

// Persist cart to localStorage as [{id, qty}, ...]
function saveCartToStorage() {
  try {
    const arr = Array.from(cart.entries()).map(([id, { qty }]) => ({ id, qty }))
    localStorage.setItem('cart', JSON.stringify(arr))
  } catch (e) {
    console.warn('Failed to save cart to storage', e)
  }
}

// Load cart from localStorage and rebuild Map
function loadCartFromStorage() {
  try {
    const raw = localStorage.getItem('cart')
    if (!raw) return
    const arr = JSON.parse(raw)
    if (!Array.isArray(arr)) return
    cart.clear()
    arr.forEach(({ id, qty }) => {
      const item = menuItems.find((m) => m.id === id)
      if (item) {
        cart.set(Number(id), { item, qty: Number(qty) })
      }
    })
  } catch (e) {
    console.warn('Failed to load cart from storage', e)
  }
}

// Show orders page
function showOrdersPage() {
  if (menuSection) menuSection.style.display = "none"
  if (cartSection) cartSection.style.display = "none"
  if (heroSection) heroSection.style.display = "none"
  if (ordersPage) ordersPage.style.display = "block"
  renderOrders()
}

// Show menu page
function showMenuPage() {
  if (ordersPage) ordersPage.style.display = "none"
  if (menuSection) menuSection.style.display = "block"
  if (cartSection) cartSection.style.display = "block"
  if (heroSection) heroSection.style.display = "grid"
}

// Render orders
function renderOrders() {
  if (!ordersList || !currentUser) return

  const orders = userOrders[currentUser.email] || []
  ordersList.innerHTML = ""

  if (orders.length === 0) {
    ordersList.innerHTML =
      '<div class="empty-orders"><p>You have no orders yet. Start ordering Yummy food!</p></div>'
    return
  }

  orders.forEach((order) => {
    const orderDiv = document.createElement("div")
    orderDiv.className = "order-item"

    const itemsText = order.items.map((item) => `${item.name} (x${item.qty})`).join(", ")

    orderDiv.innerHTML = `
      <div class="order-item-header">
        <span class="order-id">Order #${order.id}</span>
        <span class="order-date">${order.date}</span>
      </div>
      <div class="order-items">${itemsText}</div>
      <div class="order-total">Total: PKR ${order.total}</div>
      <div class="order-status">
        <span class="status-badge">${order.status}</span>
      </div>
    `

    ordersList.appendChild(orderDiv)
  })
}

// Update UI for logged in user
function updateUIForLoggedIn() {
  if (loginBtn) loginBtn.style.display = "none"
  if (userProfile) userProfile.style.display = "flex"
  if (userName) userName.textContent = currentUser.name
}

// Update UI for logged out user
function updateUIForLoggedOut() {
  if (loginBtn) loginBtn.style.display = "block"
  if (userProfile) userProfile.style.display = "none"
  showMenuPage()
}

// Logout
function handleLogout() {
  currentUser = null
  localStorage.removeItem("currentUser")
  updateUIForLoggedOut()
}

// Save orders to localStorage
function saveOrdersToStorage() {
  localStorage.setItem("userOrders", JSON.stringify(userOrders))
}

// Setup event listeners
function setupEventListeners() {
  // Menu grid click (event delegation)
  if (menuGrid) {
    menuGrid.addEventListener("click", (e) => {
      const btn = e.target.closest(".btn-add")
      if (btn) {
        e.preventDefault()
        const id = Number(btn.dataset.id)
        console.log('Add to cart clicked, id=', id)
        addToCart(id)
      }
    })
  }

  // Checkout button
  if (checkoutBtn) {
    checkoutBtn.addEventListener("click", handleCheckout)
  }

  // Logout button
  if (logoutBtn) {
    logoutBtn.addEventListener("click", handleLogout)
  }

  // View orders button
  if (viewOrdersBtn) {
    viewOrdersBtn.addEventListener("click", showOrdersPage)
  }

  // View Cart buttons (navigate to full cart page)
  if (viewCartBtnInline) {
    viewCartBtnInline.addEventListener('click', () => { window.location.href = 'cart.html' })
  }
  if (viewCartBtn) {
    viewCartBtn.addEventListener('click', () => { window.location.href = 'cart.html' })
  }

  // Back to menu button
  if (backToMenuBtn) {
    backToMenuBtn.addEventListener("click", showMenuPage)
  }

  // Hero CTA buttons: Explore Menu -> scroll to #menu; Start Ordering -> open order panel
  const exploreBtn = document.querySelector('.secondary-btn')
  const startBtn = document.querySelector('.order-now-btn')
  const orderArea = document.getElementById('orderArea')
  const orderCloseBtn = document.getElementById('orderCloseBtn')
  const orderAreaBody = document.getElementById('orderAreaBody')

  if (exploreBtn) {
    exploreBtn.addEventListener('click', (e) => {
      e.preventDefault()
      const menu = document.getElementById('menu')
      if (menu && menu.scrollIntoView) {
        menu.scrollIntoView({ behavior: 'smooth', block: 'start' })
        // Make focusable and move focus for accessibility
        if (!menu.hasAttribute('tabindex')) menu.setAttribute('tabindex', '-1')
        menu.focus && menu.focus()
      }
    })
  }

  if (startBtn) {
    startBtn.addEventListener('click', (e) => {
      e.preventDefault()
      if (orderArea) {
        orderArea.classList.add('open')
        orderArea.setAttribute('aria-hidden', 'false')
        // Scroll to bottom so the fixed panel is visible on short screens
        window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' })
        // Focus the order area body for keyboard users
        if (orderAreaBody && orderAreaBody.focus) {
          orderAreaBody.focus()
        }
      }
    })
  }

  if (orderCloseBtn) {
    orderCloseBtn.addEventListener('click', () => {
      if (orderArea) {
        orderArea.classList.remove('open')
        orderArea.setAttribute('aria-hidden', 'true')
      }
    })
  }
}

// Initialize when DOM is ready
document.addEventListener("DOMContentLoaded", init)