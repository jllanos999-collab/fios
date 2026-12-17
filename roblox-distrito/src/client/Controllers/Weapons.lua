-- Armas (cliente): disparo con retroceso, mira, munición, trazadoras, marcadores de impacto,
-- menú de equipamiento de La Jaula, feed de bajas y HUD del desafío de dianas.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ContextActionService = game:GetService("ContextActionService")
local TweenService = game:GetService("TweenService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local Theme = require(script.Parent.Parent.UI.Theme)
local HUD = require(script.Parent.HUD)
local Effects = require(script.Parent.Effects)

local W = Config.Weapons
local C = Theme.Colors
local player = Players.LocalPlayer
local mouse = player:GetMouse()
local Weapons = {}

local fireEvent = Net.Event("WeaponFire")
local reloadEvent = Net.Event("WeaponReload")

local gui = Theme.Screen("WeaponsHUD", 8)
local crosshair, ammoBox, ammoLabel, nameLabel, hitmarker, scopeFrame, feed
local current: Tool? = nil
local triggerDown = false
local lastShot = 0
local recoil = 0
local spreadBloom = 0
local aiming = false
local defaultFov = 70

--------------------------------------------------------------------------------
-- HUD
--------------------------------------------------------------------------------

local function buildHUD()
	crosshair = Theme.Frame(gui, UDim2.fromOffset(44, 44), UDim2.fromScale(0.5, 0.5), C.Bg, 1)
	crosshair.AnchorPoint = Vector2.new(0.5, 0.5)
	crosshair.Visible = false
	for i, d in { Vector2.new(0, -1), Vector2.new(0, 1), Vector2.new(-1, 0), Vector2.new(1, 0) } do
		local l = Theme.Frame(crosshair, if d.X == 0 then UDim2.fromOffset(2, 9) else UDim2.fromOffset(9, 2), nil, Color3.new(1, 1, 1))
		l.Name = "Line" .. i
		l.AnchorPoint = Vector2.new(0.5, 0.5)
		l.Position = UDim2.new(0.5, d.X * 10, 0.5, d.Y * 10)
		Theme.Stroke(l, Color3.new(0, 0, 0), 1, 0.4)
	end
	local dot = Theme.Frame(crosshair, UDim2.fromOffset(3, 3), UDim2.fromScale(0.5, 0.5), Color3.new(1, 1, 1))
	dot.AnchorPoint = Vector2.new(0.5, 0.5)

	hitmarker = Theme.Label(gui, "✕", UDim2.fromOffset(40, 40), UDim2.fromScale(0.5, 0.5), { Font = Theme.FontHeavy, Color = Color3.new(1, 1, 1), Max = 36 })
	hitmarker.AnchorPoint = Vector2.new(0.5, 0.5)
	hitmarker.TextTransparency = 1

	ammoBox = Theme.Frame(gui, UDim2.fromOffset(220, 70), UDim2.new(1, -236, 1, -150), C.Panel, 0.1)
	Theme.Corner(ammoBox, 12)
	Theme.Stroke(ammoBox, C.Accent2, 2, 0.2)
	ammoBox.Visible = false
	nameLabel = Theme.Label(ammoBox, "", UDim2.new(1, -16, 0, 22), UDim2.fromOffset(8, 6), { Font = Theme.FontBody, Color = C.Muted, AlignX = Enum.TextXAlignment.Right, Max = 16 })
	ammoLabel = Theme.Label(ammoBox, "", UDim2.new(1, -16, 0, 36), UDim2.fromOffset(8, 28), { Font = Theme.FontHeavy, AlignX = Enum.TextXAlignment.Right, Max = 32 })

	scopeFrame = Theme.Frame(gui, UDim2.fromScale(1, 1), nil, Color3.new(0, 0, 0), 1)
	scopeFrame.Visible = false
	local ring = Theme.Frame(scopeFrame, UDim2.fromScale(0.7, 0.7), UDim2.fromScale(0.5, 0.5), Color3.new(0, 0, 0), 1)
	ring.AnchorPoint = Vector2.new(0.5, 0.5)
	local ar = Instance.new("UIAspectRatioConstraint")
	ar.Parent = ring
	Theme.Corner(ring, 9999)
	Theme.Stroke(ring, Color3.new(0, 0, 0), 60, 0)
	Theme.Frame(ring, UDim2.new(1, 0, 0, 1), UDim2.fromScale(0, 0.5), Color3.new(0, 0, 0))
	Theme.Frame(ring, UDim2.new(0, 1, 1, 0), UDim2.fromScale(0.5, 0), Color3.new(0, 0, 0))

	feed = Theme.Frame(gui, UDim2.fromOffset(340, 200), UDim2.new(1, -356, 0, 380), C.Bg, 1)
	local list = Theme.List(feed, 4, false, Enum.HorizontalAlignment.Right)
	list.VerticalAlignment = Enum.VerticalAlignment.Top
end

local function feedLine(text: string, color: Color3?)
	local l = Theme.Label(feed, text, UDim2.new(1, 0, 0, 26), nil, { Font = Theme.Font, Color = color or C.Text, AlignX = Enum.TextXAlignment.Right, Stroke = true, Max = 17 })
	task.delay(6, function()
		TweenService:Create(l, TweenInfo.new(0.4), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
		task.wait(0.4)
		l:Destroy()
	end)
	local count = 0
	for _, c in feed:GetChildren() do
		if c:IsA("TextLabel") then
			count += 1
		end
	end
	if count > 6 then
		for _, c in feed:GetChildren() do
			if c:IsA("TextLabel") then
				c:Destroy()
				break
			end
		end
	end
end

local function refreshAmmo()
	if not current then
		ammoBox.Visible = false
		return
	end
	local def = W[current:GetAttribute("Weapon")]
	ammoBox.Visible = true
	nameLabel.Text = def.Display
	local ammo = current:GetAttribute("Ammo") or 0
	if current:GetAttribute("Reloading") then
		ammoLabel.Text = "RECARGANDO..."
		ammoLabel.TextColor3 = C.Gold
	else
		ammoLabel.Text = ammo .. " / " .. def.Mag
		ammoLabel.TextColor3 = if ammo == 0 then C.Bad elseif ammo <= def.Mag * 0.25 then C.Gold else C.Text
	end
end

--------------------------------------------------------------------------------
-- Disparo
--------------------------------------------------------------------------------

local function setAim(on: boolean)
	if not current then
		on = false
	end
	aiming = on
	local def = current and W[current:GetAttribute("Weapon")]
	local cam = workspace.CurrentCamera
	local scoped = on and def and def.Scope
	scopeFrame.Visible = scoped == true
	TweenService:Create(cam, TweenInfo.new(0.15), { FieldOfView = if scoped then 22 elseif on then 55 else defaultFov }):Play()
	UserInputService.MouseIconEnabled = not scoped
end

local function aimRay(): (Vector3, Vector3)
	local cam = workspace.CurrentCamera
	local pos
	if UserInputService.TouchEnabled and not UserInputService.MouseEnabled then
		local vp = cam.ViewportSize
		pos = Vector2.new(vp.X / 2, vp.Y / 2)
	else
		pos = UserInputService:GetMouseLocation()
	end
	local ray = cam:ViewportPointToRay(pos.X, pos.Y)
	return ray.Origin, ray.Direction
end

local function shoot()
	local tool = current
	if not tool or tool:GetAttribute("Reloading") then
		return
	end
	local name = tool:GetAttribute("Weapon")
	local def = W[name]
	local now = os.clock()
	if now - lastShot < def.FireRate then
		return
	end
	local ammo = tool:GetAttribute("Ammo") or 0
	if ammo <= 0 then
		reloadEvent:FireServer(name)
		return
	end
	lastShot = now
	local char = player.Character
	local head = char and char:FindFirstChild("Head") :: BasePart?
	local handle = tool:FindFirstChild("Handle") :: BasePart?
	if not head or not handle then
		return
	end
	-- punto al que apunta la cámara
	local camOrigin, camDir = aimRay()
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { char }
	local camHit = workspace:Raycast(camOrigin, camDir * def.Range, params)
	local aimPoint = if camHit then camHit.Position else camOrigin + camDir * def.Range
	local origin = head.Position
	local baseDir = (aimPoint - origin).Unit
	local spread = def.Spread + spreadBloom
	if aiming then
		spread *= 0.5
	end
	local dirs = {}
	local muzzle = handle:FindFirstChild("Muzzle") :: Attachment?
	local muzzlePos = if muzzle then muzzle.WorldPosition else handle.Position
	for _ = 1, def.Pellets do
		local cf = CFrame.lookAt(Vector3.zero, baseDir) * CFrame.Angles(math.rad((math.random() - 0.5) * spread), math.rad((math.random() - 0.5) * spread), 0)
		local d = cf.LookVector
		table.insert(dirs, d)
		local hit = workspace:Raycast(origin, d * def.Range, params)
		Effects.Tracer(muzzlePos, if hit then hit.Position else origin + d * def.Range, def.Color, if name == "Rifle" then 0.14 else 0.07)
		if hit then
			Effects.Burst(hit.Position, def.Color, 4, 0.4)
		end
	end
	fireEvent:FireServer(name, origin, dirs)
	-- retroceso y efectos
	recoil += if name == "Rifle" then 3.2 elseif name == "Escopeta" then 2.6 elseif name == "Subfusil" then 0.7 else 1.2
	spreadBloom = math.min(spreadBloom + def.Spread * 0.35, def.Spread * 2)
	Effects.Shake(if name == "Escopeta" or name == "Rifle" then 0.9 else 0.3)
	Theme.PlaySound(if name == "Escopeta" then Config.Sounds.ShotgunShot else Config.Sounds.Gunshot, 0.5, 0.95 + math.random() * 0.1)
	local flash = Instance.new("PointLight")
	flash.Color = def.Color
	flash.Range = 10
	flash.Brightness = 5
	flash.Parent = handle
	task.delay(0.05, function()
		flash:Destroy()
	end)
	for _, l in crosshair:GetChildren() do
		if l:IsA("Frame") and l.Name:find("Line") then
			local p = l.Position
			local dx = if p.X.Offset ~= 0 then math.sign(p.X.Offset) * 6 else 0
			local dy = if p.Y.Offset ~= 0 then math.sign(p.Y.Offset) * 6 else 0
			l.Position = p + UDim2.fromOffset(dx, dy)
			TweenService:Create(l, TweenInfo.new(0.15), { Position = p }):Play()
		end
	end
end

local function onAction(name: string, inputState: Enum.UserInputState)
	if not current then
		return Enum.ContextActionResult.Pass
	end
	if name == "WeaponFire" then
		triggerDown = inputState == Enum.UserInputState.Begin
		if triggerDown then
			shoot()
		end
	elseif name == "WeaponAim" then
		setAim(inputState == Enum.UserInputState.Begin)
	elseif name == "WeaponReload" and inputState == Enum.UserInputState.Begin then
		reloadEvent:FireServer(current:GetAttribute("Weapon"))
		Theme.PlaySound(Config.Sounds.Reload, 0.5)
	end
	return Enum.ContextActionResult.Sink
end

local ammoConns = {}
local function equip(tool: Tool)
	current = tool
	crosshair.Visible = true
	UserInputService.MouseIconEnabled = false
	for _, c in ammoConns do
		c:Disconnect()
	end
	ammoConns = {
		tool:GetAttributeChangedSignal("Ammo"):Connect(refreshAmmo),
		tool:GetAttributeChangedSignal("Reloading"):Connect(refreshAmmo),
	}
	refreshAmmo()
	ContextActionService:BindActionAtPriority("WeaponFire", onAction, true, 2500, Enum.UserInputType.MouseButton1, Enum.KeyCode.ButtonR2)
	ContextActionService:BindActionAtPriority("WeaponAim", onAction, true, 2500, Enum.UserInputType.MouseButton2, Enum.KeyCode.ButtonL2)
	ContextActionService:BindActionAtPriority("WeaponReload", onAction, true, 2500, Enum.KeyCode.R, Enum.KeyCode.ButtonX)
	ContextActionService:SetTitle("WeaponFire", "Disparar")
	ContextActionService:SetTitle("WeaponAim", "Apuntar")
	ContextActionService:SetTitle("WeaponReload", "Recargar")
	ContextActionService:SetPosition("WeaponFire", UDim2.new(1, -150, 1, -170))
	ContextActionService:SetPosition("WeaponAim", UDim2.new(1, -230, 1, -110))
	ContextActionService:SetPosition("WeaponReload", UDim2.new(1, -90, 1, -230))
end

local function unequip()
	current = nil
	triggerDown = false
	setAim(false)
	crosshair.Visible = false
	ammoBox.Visible = false
	UserInputService.MouseIconEnabled = true
	for _, c in ammoConns do
		c:Disconnect()
	end
	ammoConns = {}
	for _, n in { "WeaponFire", "WeaponAim", "WeaponReload" } do
		ContextActionService:UnbindAction(n)
	end
end

local function watchCharacter(char: Model)
	unequip()
	char.ChildAdded:Connect(function(c)
		if c:IsA("Tool") and c:GetAttribute("Weapon") then
			equip(c)
		end
	end)
	char.ChildRemoved:Connect(function(c)
		if c == current then
			unequip()
		end
	end)
	local hum = char:WaitForChild("Humanoid", 10) :: Humanoid?
	if hum then
		hum.Died:Connect(unequip)
	end
end

--------------------------------------------------------------------------------
-- Menú de La Jaula y desafío de dianas
--------------------------------------------------------------------------------

local function openLoadout()
	local _, content, close = Theme.Modal("ArenaLoadout", "🔫  La Jaula · elige tu arma principal", UDim2.fromOffset(680, 330), C.Accent2)
	local row = Theme.Frame(content, UDim2.fromScale(1, 1), nil, C.Bg, 1)
	Theme.List(row, 10, true, Enum.HorizontalAlignment.Center)
	for i, name in Config.WeaponOrder do
		local def = W[name]
		local card = Theme.Frame(row, UDim2.new(0.25, -8, 1, 0), nil, C.Panel2)
		card.LayoutOrder = i
		Theme.Corner(card, 12)
		Theme.Stroke(card, def.Color, 2, 0.3)
		Theme.Label(card, def.Display, UDim2.new(1, -12, 0, 44), UDim2.fromOffset(6, 8), { Font = Theme.FontHeavy, Color = def.Color, Max = 20 })
		local dps = math.floor(def.Damage * def.Pellets / def.FireRate)
		Theme.Label(card, string.format("Daño %d%s\nCadencia %.1f/s\nCargador %d\nDPS ~%d", def.Damage, if def.Pellets > 1 then " x" .. def.Pellets else "", 1 / def.FireRate, def.Mag, dps), UDim2.new(1, -12, 0, 110), UDim2.fromOffset(6, 56), { Font = Theme.FontBody, Max = 15 })
		Theme.Button(card, "Entrar", UDim2.new(1, -20, 0, 42), UDim2.new(0, 10, 1, -54), def.Color, function()
			Net.Event("ArenaLoadout"):FireServer(name)
			close()
		end)
	end
end

local rangeGui: ScreenGui? = nil
local function rangeStart(seconds: number)
	local g = Theme.Screen("RangeHUD", 9)
	rangeGui = g
	local panel = Theme.Frame(g, UDim2.fromOffset(300, 96), UDim2.new(0.5, -150, 0, 14), C.Panel, 0.1)
	Theme.Corner(panel, 14)
	Theme.Stroke(panel, C.Accent2, 2, 0.2)
	local timeL = Theme.Label(panel, "3", UDim2.new(1, 0, 0, 44), UDim2.fromOffset(0, 6), { Font = Theme.FontHeavy, Color = C.Gold, Max = 38 })
	local scoreL = Theme.Label(panel, "0 pts", UDim2.new(1, 0, 0, 34), UDim2.fromOffset(0, 54), { Font = Theme.FontHeavy, Max = 28 })
	scoreL.Name = "Score"
	task.spawn(function()
		for i = 3, 1, -1 do
			timeL.Text = "Prepárate · " .. i
			task.wait(1)
		end
		local ends = os.clock() + seconds
		while g.Parent and os.clock() < ends do
			timeL.Text = string.format("%.1f s", ends - os.clock())
			task.wait(0.1)
		end
		timeL.Text = "¡Tiempo!"
	end)
end

local function onRange(d)
	if d.Kind == "Start" then
		rangeStart(d.Time)
		HUD.Toast("¡Desafío de tiro! Más puntos cuanto más al centro y más lejos.", "Info")
	elseif d.Kind == "Hit" then
		Effects.Float(d.Position, (if d.Bull then "🎯 " else "") .. "+" .. d.Points, if d.Bull then C.Gold else C.Text, d.Bull)
		Theme.PlaySound(Config.Sounds.HitMarker, 0.5)
		if rangeGui then
			local s = rangeGui:FindFirstChild("Score", true) :: TextLabel?
			if s then
				s.Text = d.Score .. " pts"
			end
		end
	elseif d.Kind == "End" then
		local acc = if d.Shots > 0 then math.floor(d.Hits / d.Shots * 100) else 0
		HUD.Toast(string.format("Desafío terminado: %d pts · %d dianas · %d%% de precisión%s", d.Score, d.Hits, acc, if d.Best then " · ¡NUEVO RÉCORD!" else ""), if d.Best then "Event" else "Success")
		if rangeGui then
			local g = rangeGui
			rangeGui = nil
			task.delay(2.5, function()
				g:Destroy()
			end)
		end
	end
end

local function onArena(d)
	if d.Kind == "Joined" then
		HUD.Toast("Entraste a La Jaula con " .. W[d.Weapon].Display .. " · " .. d.Players .. " jugador(es) dentro", "Info")
	elseif d.Kind == "Left" then
		HUD.Toast("Saliste de La Jaula.", "Info")
	elseif d.Kind == "Kill" then
		if d.Killer then
			local me = player.DisplayName
			local color = if d.Killer == me then C.Gold elseif d.Victim == me then C.Bad else C.Text
			feedLine(d.Killer .. "  [" .. (d.Weapon or "?") .. "]  " .. d.Victim, color)
		else
			feedLine("💀 " .. d.Victim, C.Muted)
		end
	elseif d.Kind == "Feed" then
		feedLine(d.Text, if d.Hot then C.Accent else C.Muted)
	end
end

--------------------------------------------------------------------------------

function Weapons.Start()
	buildHUD()
	defaultFov = workspace.CurrentCamera.FieldOfView
	if player.Character then
		watchCharacter(player.Character)
	end
	player.CharacterAdded:Connect(watchCharacter)

	RunService.RenderStepped:Connect(function(dt)
		if current then
			local def = W[current:GetAttribute("Weapon")]
			if triggerDown and def.Auto then
				shoot()
			end
			-- retroceso de cámara que vuelve suave
			if recoil > 0.01 then
				local kick = recoil * math.min(1, dt * 20)
				recoil -= kick
				local cam = workspace.CurrentCamera
				cam.CFrame = cam.CFrame * CFrame.Angles(math.rad(kick), 0, 0)
			end
			spreadBloom = math.max(0, spreadBloom - dt * def.Spread * 3)
			local gap = 10 + spreadBloom * 4 + (if aiming then -4 else 0)
			for _, l in crosshair:GetChildren() do
				if l:IsA("Frame") and l.Name:find("Line") then
					local p = l.Position
					if p.X.Offset ~= 0 then
						l.Position = UDim2.new(0.5, math.sign(p.X.Offset) * gap, 0.5, 0)
					elseif p.Y.Offset ~= 0 then
						l.Position = UDim2.new(0.5, 0, 0.5, math.sign(p.Y.Offset) * gap)
					end
				end
			end
			local touch = UserInputService.TouchEnabled and not UserInputService.MouseEnabled
			if not touch then
				local m = UserInputService:GetMouseLocation()
				crosshair.Position = UDim2.fromOffset(m.X, m.Y)
				hitmarker.Position = crosshair.Position
			end
		end
	end)

	Net.Event("WeaponFx").OnClientEvent:Connect(function(d)
		if d.Kind == "HitMarker" then
			hitmarker.TextColor3 = if d.Kill then C.Bad elseif d.Head then C.Gold else Color3.new(1, 1, 1)
			hitmarker.TextTransparency = 0
			hitmarker.Size = UDim2.fromOffset(if d.Kill then 60 else 40, if d.Kill then 60 else 40)
			TweenService:Create(hitmarker, TweenInfo.new(0.35), { TextTransparency = 1 }):Play()
			Theme.PlaySound(Config.Sounds.HitMarker, 0.6, if d.Head then 1.3 else 1)
		elseif d.Kind == "Shot" then
			local def = W[d.Weapon]
			local tool = d.Shooter and d.Shooter:FindFirstChildOfClass("Tool")
			local handle = tool and tool:FindFirstChild("Handle")
			local muzzle = handle and handle:FindFirstChild("Muzzle")
			local from = if muzzle then muzzle.WorldPosition else d.Origin
			for _, p in d.Hits do
				Effects.Tracer(from, p, def.Color, 0.07)
			end
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
			if root and (root.Position - d.Origin).Magnitude < 160 then
				Theme.PlaySound(if d.Weapon == "Escopeta" then Config.Sounds.ShotgunShot else Config.Sounds.Gunshot, 0.3)
			end
		end
	end)
	Net.Event("ArenaLoadout").OnClientEvent:Connect(openLoadout)
	Net.Event("ArenaEvent").OnClientEvent:Connect(onArena)
	Net.Event("RangeEvent").OnClientEvent:Connect(onRange)
	local _ = mouse
end

return Weapons
