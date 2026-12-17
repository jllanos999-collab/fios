-- HUD principal: fichas, avisos, cartel de zona, mapa de viaje y perfil.

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local Theme = require(script.Parent.Parent.UI.Theme)

local HUD = {}

local player = Players.LocalPlayer
local C = Theme.Colors
local profile = nil
local profileListeners = {}

local gui = Theme.Screen("DistritoHUD", 5)
local toastHolder
local coinsLabel
local shownCoins = 0
local zoneBanner
local currentZone = nil
local zoneListeners = {}

--------------------------------------------------------------------------------
-- Avisos (toasts)
--------------------------------------------------------------------------------

local KIND_COLORS = {
	Info = C.Accent2,
	Success = C.Good,
	Error = C.Bad,
	Event = C.Gold,
	Coins = C.Gold,
}

function HUD.Toast(text: string, kind: string?)
	local color = KIND_COLORS[kind or "Info"] or C.Accent2
	local t = Theme.Frame(toastHolder, UDim2.new(1, 0, 0, 46), nil, C.Panel, 0.08)
	Theme.Corner(t, 10)
	Theme.Stroke(t, color, 1.5, 0.2)
	local bar = Theme.Frame(t, UDim2.new(0, 5, 1, -12), UDim2.fromOffset(8, 6), color)
	Theme.Corner(bar, 3)
	local l = Theme.Label(t, text, UDim2.new(1, -28, 1, -8), UDim2.fromOffset(20, 4), { Font = Theme.FontBody, AlignX = Enum.TextXAlignment.Left, Max = 18 })
	local scale = Instance.new("UIScale")
	scale.Scale = 0.7
	scale.Parent = t
	TweenService:Create(scale, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	task.delay(4.5, function()
		TweenService:Create(t, TweenInfo.new(0.3), { BackgroundTransparency = 1 }):Play()
		TweenService:Create(l, TweenInfo.new(0.3), { TextTransparency = 1 }):Play()
		task.wait(0.3)
		t:Destroy()
	end)
	-- máximo 5 visibles
	local items = {}
	for _, c in toastHolder:GetChildren() do
		if c:IsA("Frame") then
			table.insert(items, c)
		end
	end
	if #items > 5 then
		items[1]:Destroy()
	end
end

-- Texto flotante de fichas ganadas/perdidas
local function coinPop(amount: number)
	local l = Theme.Label(gui, (if amount > 0 then "+" else "") .. amount .. " 🪙", UDim2.fromOffset(160, 34), UDim2.new(1, -190, 0, 64), { Font = Theme.FontHeavy, Color = if amount > 0 then C.Gold else C.Bad, Stroke = true, Max = 26 })
	TweenService:Create(l, TweenInfo.new(1.2, Enum.EasingStyle.Quad), { Position = l.Position + UDim2.fromOffset(0, -40), TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
	task.delay(1.3, function()
		l:Destroy()
	end)
	Theme.PlaySound(Config.Sounds.Coins, 0.5)
end

--------------------------------------------------------------------------------
-- Perfil
--------------------------------------------------------------------------------

function HUD.Profile()
	return profile
end

function HUD.OnProfile(cb)
	table.insert(profileListeners, cb)
	if profile then
		task.spawn(cb, profile)
	end
end

local function setProfile(p)
	profile = p
	for _, cb in profileListeners do
		task.spawn(cb, p)
	end
end

--------------------------------------------------------------------------------
-- Zonas
--------------------------------------------------------------------------------

function HUD.Zone()
	return currentZone
end

function HUD.OnZone(cb)
	table.insert(zoneListeners, cb)
end

local function zoneAt(pos: Vector3): string?
	for name, z in Config.Zones do
		local half = z.Size / 2
		local d = pos - z.Center
		if math.abs(d.X) <= half.X and math.abs(d.Z) <= half.Z and d.Y > -half.Y and d.Y < half.Y + 20 then
			return name
		end
	end
	return nil
end

local function showBanner(name: string)
	local z = Config.Zones[name]
	if not z then
		return
	end
	zoneBanner.Title.Text = z.Display
	zoneBanner.Title.TextColor3 = z.Color
	zoneBanner.Sub.Text = z.Subtitle
	zoneBanner.Line.BackgroundColor3 = z.Color
	zoneBanner.Visible = true
	zoneBanner.Position = UDim2.new(0.5, 0, 0, 70)
	zoneBanner.GroupTransparency = 1
	TweenService:Create(zoneBanner, TweenInfo.new(0.4, Enum.EasingStyle.Quad), { GroupTransparency = 0, Position = UDim2.new(0.5, 0, 0, 90) }):Play()
	local token = {}
	zoneBanner:SetAttribute("Token", tostring(token))
	task.delay(3.2, function()
		if zoneBanner:GetAttribute("Token") == tostring(token) then
			TweenService:Create(zoneBanner, TweenInfo.new(0.5), { GroupTransparency = 1 }):Play()
		end
	end)
end

--------------------------------------------------------------------------------
-- Menús: mapa de viaje y perfil
--------------------------------------------------------------------------------

local function openTravel()
	local _, content, close = Theme.Modal("TravelMenu", "🗺  Viajar por el distrito", UDim2.fromOffset(560, 520), C.Accent2)
	local grid = Instance.new("UIGridLayout")
	grid.CellSize = UDim2.new(0.5, -6, 0, 92)
	grid.CellPadding = UDim2.fromOffset(12, 12)
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.Parent = content
	for i, name in Config.ZoneOrder do
		local z = Config.Zones[name]
		local locked = z.Secret and not (profile and profile.SecretFound)
		local card = Instance.new("TextButton")
		card.AutoButtonColor = false
		card.Text = ""
		card.LayoutOrder = i
		card.BackgroundColor3 = C.Panel2
		card.Parent = content
		Theme.Corner(card, 12)
		Theme.Stroke(card, if locked then C.Stroke else z.Color, 2, 0.2)
		local stripe = Theme.Frame(card, UDim2.new(0, 6, 1, -16), UDim2.fromOffset(8, 8), if locked then C.Muted else z.Color)
		Theme.Corner(stripe, 3)
		Theme.Label(card, if locked then "🔒 ???" else z.Display, UDim2.new(1, -30, 0, 32), UDim2.fromOffset(22, 10), { Font = Theme.FontHeavy, AlignX = Enum.TextXAlignment.Left, Max = 20 })
		Theme.Label(card, if locked then "Un rumor habla de una rejilla en un callejón..." else z.Subtitle, UDim2.new(1, -30, 0, 36), UDim2.fromOffset(22, 44), { Font = Theme.FontBody, AlignX = Enum.TextXAlignment.Left, Color = C.Muted, Max = 15 })
		card.Activated:Connect(function()
			if locked then
				HUD.Toast("Ese lugar todavía es un secreto...", "Error")
				return
			end
			Theme.Click()
			Net.Event("ZoneTeleport"):FireServer(name)
			close()
		end)
	end
end

local function openProfile()
	local _, content, _ = Theme.Modal("ProfileMenu", "👤  " .. player.DisplayName, UDim2.fromOffset(520, 470), C.Gold)
	local p = profile
	if not p then
		Theme.Label(content, "Cargando...", UDim2.fromScale(1, 0.2))
		return
	end
	Theme.List(content, 10)
	local rows = {
		{ "🪙 " .. Config.Currency, tostring(p.Coins) },
		{ "🥊 Boxeo", string.format("%d V · %d D · %d KO · Estilo: %s", p.Boxing.Wins, p.Boxing.Losses, p.Boxing.KOs, p.BoxStyle) },
		{ "🎯 Tiro", string.format("%d bajas · %d muertes · Récord dianas: %d", p.Shooting.Kills, p.Shooting.Deaths, p.Shooting.BestRange) },
		{ "🎨 Arte", string.format("%d vendidas · %d ganadas · %d en propinas", p.Art.Sold, p.Art.Earned, p.Art.Tips) },
		{ "🎩 Magnate", string.format("%d victorias en %d partidas", p.Magnate.Wins, p.Magnate.Played) },
		{ if p.SecretFound then "🔴 Ruleta" else "🔒 ???", if p.SecretFound then string.format("%d V · %d D", p.Roulette.Wins, p.Roulette.Losses) else "Aún no has encontrado El Sótano" },
	}
	for i, r in rows do
		local row = Theme.Frame(content, UDim2.new(1, 0, 0, 50), nil, C.Panel2)
		row.LayoutOrder = i
		Theme.Corner(row, 10)
		Theme.Label(row, r[1], UDim2.new(0.32, 0, 1, 0), UDim2.fromOffset(12, 0), { AlignX = Enum.TextXAlignment.Left, Max = 18 })
		Theme.Label(row, r[2], UDim2.new(0.66, -16, 1, 0), UDim2.new(0.34, 0, 0, 0), { Font = Theme.FontBody, AlignX = Enum.TextXAlignment.Left, Color = C.Muted, Max = 16 })
	end
end

local function openHelp()
	local _, content, _ = Theme.Modal("HelpMenu", "❔  ¿Qué hay en el distrito?", UDim2.fromOffset(600, 520), C.Accent)
	local scroll = Instance.new("ScrollingFrame")
	scroll.Size = UDim2.fromScale(1, 1)
	scroll.BackgroundTransparency = 1
	scroll.ScrollBarThickness = 6
	scroll.AutomaticCanvasSize = Enum.AutomaticSize.Y
	scroll.CanvasSize = UDim2.new()
	scroll.Parent = content
	Theme.List(scroll, 10)
	local entries = {
		{ "🥊 Gimnasio Puño de Hierro", "Únete a una esquina del ring para pelear 1v1 o pulsa [G] en el poste amarillo para hacer sparring contra un bot. Clic = jab, clic derecho = directo, Q = gancho, E = uppercut, F = guardia, Espacio = esquiva. Si caes, ¡pulsa Espacio rápido para levantarte!" },
		{ "🎯 Zona de Tiro", "Desafío de 30 s en los carriles: dianas a distintas distancias, más puntos cuanto más al centro y más lejos. En La Jaula es todos contra todos: +15 fichas por baja. R = recargar, clic derecho con el rifle = mira." },
		{ "🎨 Galería Pincel Hambriento", "Reclama un puesto, pinta en el lienzo 32×32 y pon precio a tus obras. Otros pueden comprarlas o dejarte propina. Lo que compres queda en tu colección." },
		{ "🎩 Salón Sereno", "Siéntate en la mesa de Magnate (2-4 jugadores). Compra calles, completa colores, construye casas y hoteles y lleva a la quiebra al resto. Si juegas solo, añade bots." },
		{ "🔴 ???", "Dicen que hay cuatro números escondidos por el distrito, marcados con 1º, 2º, 3º y 4º... y una rejilla oxidada que espera un código." },
		{ "🚧 Próximamente", "Nuevas atracciones en construcción al noreste de la ciudad." },
	}
	for i, e in entries do
		local card = Theme.Frame(scroll, UDim2.new(1, -10, 0, 0), nil, C.Panel2)
		card.AutomaticSize = Enum.AutomaticSize.Y
		card.LayoutOrder = i
		Theme.Corner(card, 10)
		Theme.Padding(card, 12)
		Theme.List(card, 4)
		Theme.Label(card, e[1], UDim2.new(1, 0, 0, 24), nil, { Font = Theme.FontHeavy, AlignX = Enum.TextXAlignment.Left, TextSize = 18 })
		local d = Theme.Label(card, e[2], UDim2.new(1, 0, 0, 0), nil, { Font = Theme.FontBody, AlignX = Enum.TextXAlignment.Left, Color = C.Muted, TextSize = 15 })
		d.AutomaticSize = Enum.AutomaticSize.Y
		d.LayoutOrder = 2
	end
end

--------------------------------------------------------------------------------
-- Construcción
--------------------------------------------------------------------------------

function HUD.Start()
	-- fichas (arriba a la derecha)
	local coinBox = Theme.Frame(gui, UDim2.fromOffset(190, 46), UDim2.new(1, -206, 0, 14), C.Panel, 0.1)
	Theme.Corner(coinBox, 23)
	Theme.Stroke(coinBox, C.Gold, 2, 0.2)
	Theme.Label(coinBox, "🪙", UDim2.fromOffset(40, 40), UDim2.fromOffset(6, 3), { Max = 26 })
	coinsLabel = Theme.Label(coinBox, "—", UDim2.new(1, -56, 1, -8), UDim2.fromOffset(46, 4), { Font = Theme.FontHeavy, AlignX = Enum.TextXAlignment.Left, Color = C.Gold, Max = 24 })

	-- botones laterales
	local side = Theme.Frame(gui, UDim2.fromOffset(64, 240), UDim2.new(0, 14, 0.5, -120), C.Bg, 1)
	Theme.List(side, 10)
	local buttons = {
		{ "🗺", "Viajar", openTravel, C.Accent2 },
		{ "👤", "Perfil", openProfile, C.Gold },
		{ "❔", "Ayuda", openHelp, C.Accent },
	}
	for i, b in buttons do
		local btn = Theme.Button(side, b[1], UDim2.fromOffset(60, 60), nil, C.Panel2, b[3])
		btn.LayoutOrder = i
		local stroke = btn:FindFirstChildOfClass("UIStroke")
		if stroke then
			stroke.Color = b[4]
		end
		local tip = Theme.Label(btn, b[2], UDim2.new(1, 0, 0, 14), UDim2.new(0, 0, 1, -12), { Font = Theme.FontBody, Max = 11, Color = C.Muted })
		tip.ZIndex = 2
	end

	-- avisos (arriba centro-derecha)
	toastHolder = Theme.Frame(gui, UDim2.fromOffset(360, 300), UDim2.new(1, -376, 0, 72), C.Bg, 1)
	local list = Theme.List(toastHolder, 6)
	list.VerticalAlignment = Enum.VerticalAlignment.Top

	-- cartel de zona
	zoneBanner = Instance.new("CanvasGroup")
	zoneBanner.Size = UDim2.fromOffset(520, 86)
	zoneBanner.AnchorPoint = Vector2.new(0.5, 0)
	zoneBanner.Position = UDim2.new(0.5, 0, 0, 90)
	zoneBanner.BackgroundTransparency = 1
	zoneBanner.Visible = false
	zoneBanner.Parent = gui
	local title = Theme.Label(zoneBanner, "", UDim2.new(1, 0, 0, 46), nil, { Font = Theme.FontHeavy, Max = 40, Stroke = true })
	title.Name = "Title"
	local line = Theme.Frame(zoneBanner, UDim2.new(0.5, 0, 0, 3), UDim2.new(0.25, 0, 0, 50), C.Accent)
	line.Name = "Line"
	Theme.Corner(line, 2)
	local sub = Theme.Label(zoneBanner, "", UDim2.new(1, 0, 0, 26), UDim2.fromOffset(0, 58), { Font = Theme.FontBody, Color = C.Text, Max = 20, Stroke = true })
	sub.Name = "Sub"

	-- marca de agua
	Theme.Label(gui, Config.GameName .. " · v" .. Config.Version, UDim2.fromOffset(220, 18), UDim2.new(0, 14, 1, -26), { Font = Theme.FontBody, Color = C.Muted, Max = 13, AlignX = Enum.TextXAlignment.Left })

	-- red
	Net.Event("Notify").OnClientEvent:Connect(function(data)
		if data.Kind == "Coins" then
			coinPop(data.Amount)
			if data.Text then
				HUD.Toast(data.Text .. " (" .. (if data.Amount > 0 then "+" else "") .. data.Amount .. ")", "Coins")
			end
		else
			HUD.Toast(data.Text, data.Kind)
		end
	end)
	Net.Event("DataSync").OnClientEvent:Connect(setProfile)
	task.spawn(function()
		local p = Net.Function("GetProfile"):InvokeServer()
		if p and not profile then
			setProfile(p)
		end
	end)

	-- contador animado de fichas
	RunService.RenderStepped:Connect(function(dt)
		if profile then
			local target = profile.Coins
			if shownCoins ~= target then
				local diff = target - shownCoins
				local step = math.max(1, math.abs(diff) * math.min(1, dt * 8))
				if math.abs(diff) <= step then
					shownCoins = target
				else
					shownCoins += math.sign(diff) * step
				end
				coinsLabel.Text = tostring(math.floor(shownCoins + 0.5))
			end
		end
	end)

	-- detección de zona
	task.spawn(function()
		while true do
			task.wait(0.5)
			local char = player.Character
			local root = char and char:FindFirstChild("HumanoidRootPart")
			if root then
				local z = zoneAt((root :: BasePart).Position)
				if z ~= currentZone then
					currentZone = z
					if z then
						showBanner(z)
					end
					for _, cb in zoneListeners do
						task.spawn(cb, z)
					end
				end
			end
		end
	end)

	task.delay(2, function()
		HUD.Toast("¡Bienvenido a " .. Config.GameName .. "! Pulsa 🗺 para viajar o ❔ para ver qué hacer.", "Event")
	end)
end

return HUD
