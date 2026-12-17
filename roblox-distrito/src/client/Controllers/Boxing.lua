-- Boxeo (cliente): animación procedural de todos los boxeadores, controles, HUD de pelea y efectos.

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

local B = Config.Boxing
local C = Theme.Colors
local player = Players.LocalPlayer
local Boxing = {}

local inputEvent = Net.Event("BoxInput")

--------------------------------------------------------------------------------
-- Animación procedural (funciona en R15 y R6)
--------------------------------------------------------------------------------

-- Ángulos en grados (X = levantar hacia delante, Y = girar hacia dentro, Z = abrir).
-- Definidos para el brazo derecho; el izquierdo se refleja.
local GUARD = { S = Vector3.new(68, 28, 0), E = Vector3.new(105, 0, 0) }
local BLOCK = { S = Vector3.new(96, 38, 0), E = Vector3.new(128, 0, 0) }
local PUNCH = {
	Jab = { Arm = "L", S = Vector3.new(92, 10, 0), E = Vector3.new(6, 0, 0), Waist = -18 },
	Cross = { Arm = "R", S = Vector3.new(92, 14, 0), E = Vector3.new(4, 0, 0), Waist = 30 },
	Hook = { Arm = "R", S = Vector3.new(88, 62, -40), E = Vector3.new(78, 0, 0), Waist = 42 },
	Uppercut = { Arm = "R", S = Vector3.new(128, 18, 0), E = Vector3.new(82, 0, 0), Waist = 22 },
}

local animated = {} -- [Model] = state

local function rot(v: Vector3): CFrame
	return CFrame.fromEulerAnglesYXZ(math.rad(v.X), math.rad(v.Y), math.rad(v.Z))
end

local function mirror(v: Vector3): Vector3
	return Vector3.new(v.X, -v.Y, -v.Z)
end

local function findMotor(model: Model, parentName: string, name: string): Motor6D?
	local parent = model:FindFirstChild(parentName)
	local m = parent and parent:FindFirstChild(name)
	if m and m:IsA("Motor6D") then
		return m
	end
	return nil
end

local function setupModel(model: Model)
	if animated[model] then
		return animated[model]
	end
	local r15 = model:FindFirstChild("UpperTorso") ~= nil
	local motors = {}
	if r15 then
		motors.RS = findMotor(model, "RightUpperArm", "RightShoulder")
		motors.LS = findMotor(model, "LeftUpperArm", "LeftShoulder")
		motors.RE = findMotor(model, "RightLowerArm", "RightElbow")
		motors.LE = findMotor(model, "LeftLowerArm", "LeftElbow")
		motors.Waist = findMotor(model, "UpperTorso", "Waist")
		motors.Neck = findMotor(model, "Head", "Neck")
		motors.Root = findMotor(model, "LowerTorso", "Root")
	else
		motors.RS = findMotor(model, "Torso", "Right Shoulder")
		motors.LS = findMotor(model, "Torso", "Left Shoulder")
		motors.Neck = findMotor(model, "Torso", "Neck")
		motors.Root = findMotor(model, "HumanoidRootPart", "RootJoint")
	end
	local orig = {}
	for k, m in motors do
		orig[k] = m.C0
	end
	local st = {
		Model = model,
		Motors = motors,
		Orig = orig,
		Cur = { RS = Vector3.zero, LS = Vector3.zero, RE = Vector3.zero, LE = Vector3.zero, Waist = Vector3.zero, Neck = Vector3.zero, Root = Vector3.zero },
		Drop = 0,
		Punch = nil,
		Dodge = nil,
		Flinch = 0,
	}
	animated[model] = st
	return st
end

local function restore(st)
	for k, m in st.Motors do
		if m.Parent then
			m.C0 = st.Orig[k]
		end
	end
	animated[st.Model] = nil
end

local function apply(st, key: string, angles: Vector3, drop: number?)
	local m = st.Motors[key]
	if not m then
		return
	end
	local o = st.Orig[key]
	m.C0 = CFrame.new(o.Position - Vector3.new(0, drop or 0, 0)) * rot(angles) * o.Rotation
end

local function punchWeight(p, now: number): number
	local def = B.Punches[p.Name]
	local speed = p.Speed or 1
	local t = (now - p.Start) * speed
	local w = def.Windup
	local hold = 0.07
	local back = def.Recovery * 0.7
	if t < w then
		local a = t / w
		return a * a
	elseif t < w + hold then
		return 1
	elseif t < w + hold + back then
		local a = 1 - (t - w - hold) / back
		return a * a * (3 - 2 * a)
	end
	return -1
end

local function step(st, dt: number, now: number)
	local model = st.Model
	local boxing = model:GetAttribute("Boxing")
	local down = model:GetAttribute("BoxDown")
	local block = model:GetAttribute("BoxBlock")
	local target = {
		RS = Vector3.zero, LS = Vector3.zero, RE = Vector3.zero, LE = Vector3.zero,
		Waist = Vector3.zero, Neck = Vector3.zero, Root = Vector3.zero,
	}
	local drop = 0
	if boxing then
		local pose = if block then BLOCK else GUARD
		target.RS, target.RE = pose.S, pose.E
		target.LS, target.LE = mirror(pose.S), pose.E
		target.Neck = Vector3.new(-8, 0, 0)
		-- balanceo de guardia
		local sway = math.sin(now * 5 + (model:GetAttribute("BoxCorner") == "Blue" and 1.7 or 0))
		target.Waist = Vector3.new(4, sway * 4, 0)
		target.Root = Vector3.new(0, 0, 0)
		drop = 0.15 + sway * 0.05
	end
	if down then
		target.Root = Vector3.new(70, 0, 0)
		target.RS = Vector3.new(160, 0, 40)
		target.LS = Vector3.new(160, 0, -40)
		target.RE, target.LE = Vector3.zero, Vector3.zero
		target.Neck = Vector3.new(15, 0, 0)
		drop = 1.9
	end
	-- esquiva: inclinación lateral
	if st.Dodge then
		local t = now - st.Dodge.Start
		if t > 0.35 then
			st.Dodge = nil
		else
			local k = math.sin(t / 0.35 * math.pi)
			target.Waist += Vector3.new(-10 * k, 0, st.Dodge.Side * 26 * k)
			drop += 0.6 * k
		end
	end
	-- impacto recibido
	if st.Flinch > now then
		local k = (st.Flinch - now) / 0.22
		target.Neck += Vector3.new(26 * k, 0, 0)
		target.Waist += Vector3.new(-12 * k, 0, 0)
	end

	-- suavizado
	local alpha = 1 - math.exp(-dt * 18)
	for k, v in target do
		st.Cur[k] = st.Cur[k]:Lerp(v, alpha)
	end
	st.Drop += (drop - st.Drop) * (1 - math.exp(-dt * 10))

	local out = table.clone(st.Cur)
	-- golpe (sobrescribe el brazo que golpea con una curva rápida)
	if st.Punch then
		local w = punchWeight(st.Punch, now)
		if w < 0 then
			st.Punch = nil
		else
			local def = PUNCH[st.Punch.Name]
			if def.Arm == "R" then
				out.RS = out.RS:Lerp(def.S, w)
				out.RE = out.RE:Lerp(def.E, w)
			else
				out.LS = out.LS:Lerp(mirror(def.S), w)
				out.LE = out.LE:Lerp(def.E, w)
			end
			out.Waist = out.Waist + Vector3.new(0, def.Waist * w, 0)
		end
	end

	for k, v in out do
		if k == "Root" then
			apply(st, k, v, st.Drop)
		else
			apply(st, k, v)
		end
	end
end

local function animateAll(dt: number)
	local now = os.clock()
	-- registrar nuevos boxeadores
	for _, p in Players:GetPlayers() do
		local char = p.Character
		if char and char:GetAttribute("Boxing") and not animated[char] then
			setupModel(char)
		end
	end
	for model, st in animated do
		if not model.Parent then
			animated[model] = nil
			continue
		end
		local active = model:GetAttribute("Boxing") or st.Punch or st.Dodge
		if not active then
			-- dejar volver suavemente y luego restaurar
			local settled = true
			for _, v in st.Cur do
				if v.Magnitude > 1 then
					settled = false
				end
			end
			if settled and st.Drop < 0.02 then
				restore(st)
				continue
			end
		end
		step(st, dt, now)
	end
end

--------------------------------------------------------------------------------
-- HUD de pelea
--------------------------------------------------------------------------------

local state = nil
local gui = nil
local ui = {}
local facing: Model? = nil

local function cornerColor(corner: string?): Color3
	return if corner == "Blue" then Color3.fromRGB(70, 130, 255) else Color3.fromRGB(240, 60, 70)
end

local function buildHUD(mode: string)
	gui = Theme.Screen("BoxingHUD", 10)
	ui = {}
	local myColor = cornerColor(state and state.Corner)
	local oppColor = cornerColor(if state and state.Corner == "Blue" then "Red" else "Blue")
	if mode == "Match" then
		local top = Theme.Frame(gui, UDim2.new(0.9, 0, 0, 90), UDim2.new(0.05, 0, 0, 12), C.Bg, 1)
		ui.MyName = Theme.Label(top, "", UDim2.new(0.4, 0, 0, 24), UDim2.fromScale(0, 0), { Font = Theme.FontHeavy, AlignX = Enum.TextXAlignment.Left, Stroke = true, Max = 22 })
		ui.OppName = Theme.Label(top, "", UDim2.new(0.4, 0, 0, 24), UDim2.fromScale(0.6, 0), { Font = Theme.FontHeavy, AlignX = Enum.TextXAlignment.Right, Stroke = true, Max = 22 })
		local _, myHp = Theme.Bar(top, UDim2.new(0.42, 0, 0, 22), UDim2.fromOffset(0, 28), myColor)
		local oppBack, oppHp = Theme.Bar(top, UDim2.new(0.42, 0, 0, 22), UDim2.new(0.58, 0, 0, 28), oppColor)
		oppHp.AnchorPoint = Vector2.new(1, 0)
		oppHp.Position = UDim2.fromScale(1, 0)
		local _ = oppBack
		ui.MyHp, ui.OppHp = myHp, oppHp
		local _, mySt = Theme.Bar(top, UDim2.new(0.3, 0, 0, 10), UDim2.fromOffset(0, 54), Color3.fromRGB(255, 220, 80))
		local _, oppSt = Theme.Bar(top, UDim2.new(0.3, 0, 0, 10), UDim2.new(0.7, 0, 0, 54), Color3.fromRGB(255, 220, 80))
		oppSt.AnchorPoint = Vector2.new(1, 0)
		oppSt.Position = UDim2.fromScale(1, 0)
		ui.MySt, ui.OppSt = mySt, oppSt
		ui.MyKd = Theme.Label(top, "", UDim2.new(0.3, 0, 0, 18), UDim2.fromOffset(0, 68), { Font = Theme.FontBody, AlignX = Enum.TextXAlignment.Left, Color = C.Muted, Max = 14 })
		ui.OppKd = Theme.Label(top, "", UDim2.new(0.3, 0, 0, 18), UDim2.new(0.7, 0, 0, 68), { Font = Theme.FontBody, AlignX = Enum.TextXAlignment.Right, Color = C.Muted, Max = 14 })
		local clock = Theme.Frame(top, UDim2.fromOffset(120, 64), UDim2.new(0.5, -60, 0, 0), C.Panel, 0.1)
		Theme.Corner(clock, 12)
		Theme.Stroke(clock, C.Gold, 2, 0.2)
		ui.Time = Theme.Label(clock, "1:30", UDim2.new(1, 0, 0.6, 0), nil, { Font = Theme.FontHeavy, Color = C.Gold, Max = 30 })
		ui.Round = Theme.Label(clock, "ROUND 1", UDim2.new(1, 0, 0.4, 0), UDim2.fromScale(0, 0.58), { Font = Theme.FontBody, Color = C.Muted, Max = 14 })
	else
		local panel = Theme.Frame(gui, UDim2.fromOffset(320, 86), UDim2.new(0.5, -160, 0, 14), C.Panel, 0.1)
		Theme.Corner(panel, 14)
		Theme.Stroke(panel, C.Bad, 2, 0.2)
		Theme.Label(panel, "🥊 ENTRENAMIENTO · cada 5 golpes = fichas", UDim2.new(1, -20, 0, 26), UDim2.fromOffset(10, 6), { Font = Theme.FontHeavy, Max = 16 })
		local _, st = Theme.Bar(panel, UDim2.new(1, -20, 0, 12), UDim2.fromOffset(10, 38), Color3.fromRGB(255, 220, 80))
		ui.MySt = st
		Theme.Button(panel, "Salir", UDim2.fromOffset(100, 26), UDim2.new(0.5, -50, 0, 54), C.Bad, function()
			inputEvent:FireServer("Exit")
		end)
	end
	-- combo y contra
	ui.Combo = Theme.Label(gui, "", UDim2.fromOffset(260, 50), UDim2.new(0.5, -130, 0.62, 0), { Font = Theme.FontHeavy, Color = C.Gold, Stroke = true, Max = 40 })
	ui.Counter = Theme.Label(gui, "⚡ ¡CONTRA LISTA!", UDim2.fromOffset(300, 34), UDim2.new(0.5, -150, 0.69, 0), { Font = Theme.FontHeavy, Color = C.Accent2, Stroke = true, Max = 26 })
	ui.Counter.Visible = false
	-- controles
	local isTouch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	if not isTouch then
		Theme.Label(gui, "Clic: jab · Clic der.: directo · Q: gancho · E: uppercut · F: guardia · Espacio: esquiva", UDim2.fromOffset(720, 22), UDim2.new(0.5, -360, 1, -40), { Font = Theme.FontBody, Color = C.Text, Stroke = true, Max = 16 })
	end
	-- caída
	local down = Theme.Frame(gui, UDim2.fromScale(1, 1), nil, Color3.fromRGB(60, 0, 0), 0.6)
	down.Visible = false
	ui.Down = down
	ui.DownCount = Theme.Label(down, "1", UDim2.fromOffset(200, 140), UDim2.new(0.5, -100, 0.28, 0), { Font = Theme.FontHeavy, Color = Color3.new(1, 1, 1), Stroke = true, Max = 120 })
	Theme.Label(down, if isTouch then "¡ARRIBA! Toca el botón rápido" else "¡ARRIBA! Pulsa ESPACIO rápido", UDim2.fromOffset(520, 40), UDim2.new(0.5, -260, 0.5, 0), { Font = Theme.FontHeavy, Color = C.Gold, Stroke = true, Max = 32 })
	local _, mash = Theme.Bar(down, UDim2.fromOffset(420, 22), UDim2.new(0.5, -210, 0.58, 0), C.Good)
	ui.Mash = mash
	if isTouch then
		Theme.Button(down, "¡LEVÁNTATE!", UDim2.fromOffset(220, 90), UDim2.new(0.5, -110, 0.68, 0), C.Good, function()
			inputEvent:FireServer("Mash")
			Effects.Shake(0.4)
		end)
	end
end

local function fmtTime(t: number): string
	t = math.max(0, math.ceil(t))
	return string.format("%d:%02d", t // 60, t % 60)
end

local function showResult(s)
	local won = s.Winner == (s.Me and s.Me.Name)
	local draw = s.Winner == nil
	local text = if draw then "EMPATE" elseif won then "¡VICTORIA!" else "DERROTA"
	local color = if draw then C.Muted elseif won then C.Gold else C.Bad
	local l = Theme.Label(gui, text, UDim2.fromOffset(600, 110), UDim2.new(0.5, -300, 0.3, 0), { Font = Theme.FontHeavy, Color = color, Stroke = true, Max = 90 })
	Theme.Label(gui, "por " .. (s.Method or ""), UDim2.fromOffset(400, 40), UDim2.new(0.5, -200, 0.3, 110), { Font = Theme.Font, Color = C.Text, Stroke = true, Max = 30 })
	local scale = Instance.new("UIScale")
	scale.Scale = 2
	scale.Parent = l
	TweenService:Create(scale, TweenInfo.new(0.4, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

local function updateHUD(s)
	if not gui then
		return
	end
	local me = s.Me
	if ui.MySt and me then
		Theme.SetBar(ui.MySt, me.Stamina / B.MaxStamina)
	end
	if s.Mode == "Match" and me then
		ui.MyName.Text = me.Name .. "  <font color='#a098ba' size='14'>" .. (me.Style or "") .. "</font>"
		Theme.SetBar(ui.MyHp, me.Health / B.MaxHealth)
		ui.MyKd.Text = if me.Knockdowns > 0 then ("Caídas: " .. me.Knockdowns .. "/" .. B.MaxKnockdowns) else ""
		local opp = s.Opp
		if opp then
			ui.OppName.Text = opp.Name
			Theme.SetBar(ui.OppHp, opp.Health / B.MaxHealth)
			Theme.SetBar(ui.OppSt, opp.Stamina / B.MaxStamina)
			ui.OppKd.Text = if opp.Knockdowns > 0 then ("Caídas: " .. opp.Knockdowns .. "/" .. B.MaxKnockdowns) else ""
		end
		ui.Time.Text = fmtTime(s.TimeLeft or 0)
		local phaseText = if s.Phase == "Break" then "DESCANSO" elseif s.Phase == "Countdown" then "¡PREPARADOS!" else ("ROUND " .. (s.Round or 1) .. "/" .. (s.Rounds or B.Rounds))
		ui.Round.Text = phaseText
		ui.Counter.Visible = me.Counter == true
		ui.Down.Visible = me.Down == true
		if me.Down then
			ui.DownCount.Text = tostring(B.CountSeconds - (s.Count or B.CountSeconds) + 1)
			if s.MashNeeded then
				Theme.SetBar(ui.Mash, (s.Mash or 0) / s.MashNeeded)
			end
		end
	end
	if s.Phase == "End" then
		ui.Down.Visible = false
		showResult(s)
	end
end

--------------------------------------------------------------------------------
-- Controles
--------------------------------------------------------------------------------

local blocking = false
local lastDodge = 0

local function myRoot(): BasePart?
	local char = player.Character
	return char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function dodge()
	if state and state.Me and state.Me.Down then
		inputEvent:FireServer("Mash")
		Effects.Shake(0.3)
		return
	end
	local now = os.clock()
	if now - lastDodge < B.DodgeCooldown * 0.8 then
		return
	end
	lastDodge = now
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local root = myRoot()
	if not hum or not root then
		return
	end
	local dir = hum.MoveDirection
	if dir.Magnitude < 0.1 then
		dir = -root.CFrame.LookVector
	end
	dir = Vector3.new(dir.X, 0, dir.Z).Unit
	inputEvent:FireServer("Dodge", dir)
	root.AssemblyLinearVelocity = dir * 42 + Vector3.new(0, 3, 0)
	local st = animated[char]
	if st then
		local side = if root.CFrame.RightVector:Dot(dir) > 0 then -1 else 1
		st.Dodge = { Start = os.clock(), Side = side }
	end
end

local function action(name: string, inputState: Enum.UserInputState)
	if not state then
		return Enum.ContextActionResult.Pass
	end
	if name == "BoxBlock" then
		local on = inputState == Enum.UserInputState.Begin
		if on ~= blocking then
			blocking = on
			inputEvent:FireServer("Block", on)
		end
		return Enum.ContextActionResult.Sink
	end
	if inputState ~= Enum.UserInputState.Begin then
		return Enum.ContextActionResult.Pass
	end
	if name == "BoxDodge" then
		dodge()
	elseif name == "BoxJab" then
		inputEvent:FireServer("Punch", "Jab")
	elseif name == "BoxCross" then
		inputEvent:FireServer("Punch", "Cross")
	elseif name == "BoxHook" then
		inputEvent:FireServer("Punch", "Hook")
	elseif name == "BoxUpper" then
		inputEvent:FireServer("Punch", "Uppercut")
	end
	return Enum.ContextActionResult.Sink
end

local function bindControls()
	ContextActionService:BindActionAtPriority("BoxJab", action, true, 3000, Enum.UserInputType.MouseButton1, Enum.KeyCode.ButtonR2)
	ContextActionService:BindActionAtPriority("BoxCross", action, true, 3000, Enum.UserInputType.MouseButton2, Enum.KeyCode.ButtonL2)
	ContextActionService:BindActionAtPriority("BoxHook", action, true, 3000, Enum.KeyCode.Q, Enum.KeyCode.ButtonX)
	ContextActionService:BindActionAtPriority("BoxUpper", action, true, 3000, Enum.KeyCode.E, Enum.KeyCode.ButtonY)
	ContextActionService:BindActionAtPriority("BoxBlock", action, true, 3000, Enum.KeyCode.F, Enum.KeyCode.ButtonL1)
	ContextActionService:BindActionAtPriority("BoxDodge", action, true, 3000, Enum.KeyCode.Space, Enum.KeyCode.ButtonA)
	local labels = { BoxJab = "Jab", BoxCross = "Directo", BoxHook = "Gancho", BoxUpper = "Upper", BoxBlock = "Guardia", BoxDodge = "Esquiva" }
	local positions = {
		BoxJab = UDim2.new(1, -170, 1, -170), BoxCross = UDim2.new(1, -95, 1, -200),
		BoxHook = UDim2.new(1, -245, 1, -120), BoxUpper = UDim2.new(1, -95, 1, -125),
		BoxBlock = UDim2.new(1, -245, 1, -200), BoxDodge = UDim2.new(1, -170, 1, -95),
	}
	for name, text in labels do
		ContextActionService:SetTitle(name, text)
		ContextActionService:SetPosition(name, positions[name])
	end
end

local function unbindControls()
	for _, n in { "BoxJab", "BoxCross", "BoxHook", "BoxUpper", "BoxBlock", "BoxDodge" } do
		ContextActionService:UnbindAction(n)
	end
	if blocking then
		blocking = false
	end
end

local function enter(s)
	state = s
	if gui then
		gui:Destroy()
	end
	buildHUD(s.Mode)
	bindControls()
	local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if hum and s.Mode == "Match" then
		hum.AutoRotate = false
	end
end

local function exit()
	state = nil
	facing = nil
	unbindControls()
	if gui then
		local g = gui
		gui = nil
		task.delay(0.1, function()
			g:Destroy()
		end)
	end
	local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if hum then
		hum.AutoRotate = true
	end
end

--------------------------------------------------------------------------------
-- Efectos de red
--------------------------------------------------------------------------------

local function onFx(d)
	local kind = d.Kind
	local myChar = player.Character
	if kind == "Punch" then
		local st = d.Attacker and (animated[d.Attacker] or setupModel(d.Attacker))
		if st then
			st.Punch = { Name = d.Punch, Start = os.clock(), Speed = d.Speed or 1 }
		end
	elseif kind == "Hit" then
		local pos = d.Position
		local color = if d.Blocked then Color3.fromRGB(140, 200, 255) elseif d.Counter then Color3.fromRGB(120, 220, 255) else Color3.fromRGB(255, 220, 140)
		if pos then
			Effects.Burst(pos, color, if d.Blocked then 6 else 14 + (d.Damage or 0), if d.Punch == "Uppercut" or d.Punch == "Hook" then 1.4 else 1)
			local txt = if d.Blocked then "🛡 " .. d.Damage elseif d.Counter then "⚡" .. d.Damage else tostring(d.Damage)
			Effects.Float(pos + Vector3.new(0, 1.5, 0), txt, color, d.Counter)
		end
		Theme.PlaySound(if d.Blocked then Config.Sounds.Block elseif (d.Damage or 0) >= 14 then Config.Sounds.PunchHeavy else Config.Sounds.Punch, 0.7, 0.9 + math.random() * 0.2)
		if d.Target then
			local st = animated[d.Target]
			if st and not d.Blocked then
				st.Flinch = os.clock() + 0.22
			end
			if d.Target == myChar then
				Effects.Shake(if d.Blocked then 0.6 else 1.6 + (d.Damage or 0) * 0.08)
				if not d.Blocked then
					Effects.Flash(Color3.fromRGB(255, 30, 30), 0.25, 0.3)
				end
			end
		end
		if d.Attacker == myChar and ui.Combo and (d.Combo or 0) >= 2 then
			ui.Combo.Text = "COMBO x" .. d.Combo
			ui.Combo.TextTransparency = 0
			local s = Instance.new("UIScale")
			s.Scale = 1.5
			s.Parent = ui.Combo
			TweenService:Create(s, TweenInfo.new(0.2, Enum.EasingStyle.Back), { Scale = 1 }):Play()
			task.delay(0.25, function()
				s:Destroy()
			end)
			task.delay(1, function()
				if ui.Combo then
					TweenService:Create(ui.Combo, TweenInfo.new(0.3), { TextTransparency = 1 }):Play()
				end
			end)
		end
	elseif kind == "Dodged" then
		local tgt = d.Target
		local root = tgt and tgt:FindFirstChild("HumanoidRootPart")
		if root then
			Effects.Float(root.Position + Vector3.new(0, 3, 0), if d.Perfect then "¡ESQUIVA PERFECTA!" else "esquiva", Color3.fromRGB(150, 230, 255), d.Perfect)
		end
		if tgt and tgt ~= myChar then
			local st = animated[tgt]
			if st and not st.Dodge then
				st.Dodge = { Start = os.clock(), Side = if math.random() < 0.5 then -1 else 1 }
			end
		end
	elseif kind == "Dodge" then
		local st = d.Attacker and animated[d.Attacker]
		if st and d.Attacker ~= myChar then
			local root = d.Attacker:FindFirstChild("HumanoidRootPart")
			local side = if root and root.CFrame.RightVector:Dot(d.Direction) > 0 then -1 else 1
			st.Dodge = { Start = os.clock(), Side = side }
		end
	elseif kind == "Whiff" then
		-- nada: la animación ya basta
	elseif kind == "GuardBreak" then
		local root = d.Target and d.Target:FindFirstChild("HumanoidRootPart")
		if root then
			Effects.Float(root.Position + Vector3.new(0, 3, 0), "¡GUARDIA ROTA!", C.Bad, true)
		end
	elseif kind == "Knockdown" then
		local root = d.Target and d.Target:FindFirstChild("HumanoidRootPart")
		if root then
			Effects.Float(root.Position + Vector3.new(0, 4, 0), "¡A LA LONA!", C.Gold, true)
			Effects.Burst(root.Position, C.Gold, 30, 1.6)
		end
		Theme.PlaySound(Config.Sounds.Crowd, 0.6)
		if d.Target == myChar then
			Effects.Flash(Color3.new(1, 1, 1), 0.7, 0.8)
			Effects.Shake(3)
		end
	elseif kind == "Count" then
		local root = d.Target and d.Target:FindFirstChild("HumanoidRootPart")
		if root then
			Effects.Float(root.Position + Vector3.new(0, 5, 0), tostring(d.Count), Color3.new(1, 1, 1), true)
		end
	elseif kind == "Rise" then
		local root = d.Target and d.Target:FindFirstChild("HumanoidRootPart")
		if root then
			Effects.Float(root.Position + Vector3.new(0, 4, 0), "¡SE LEVANTA!", C.Good, true)
		end
	elseif kind == "Bell" then
		local root = myRoot()
		if root and d.Position and (root.Position - d.Position).Magnitude < 90 then
			Theme.PlaySound(Config.Sounds.Bell, 0.7)
		end
	elseif kind == "RoundStart" then
		for _, m in d.Models or {} do
			if m and m.Parent then
				setupModel(m)
			end
		end
		local mine = d.Models and (d.Models[1] == myChar or d.Models[2] == myChar)
		if mine and gui then
			local l = Theme.Label(gui, "ROUND " .. d.Round, UDim2.fromOffset(500, 110), UDim2.new(0.5, -250, 0.32, 0), { Font = Theme.FontHeavy, Color = C.Gold, Stroke = true, Max = 96 })
			local s = Instance.new("UIScale")
			s.Scale = 2.2
			s.Parent = l
			TweenService:Create(s, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
			task.delay(B.CountdownTime - 1, function()
				l.Text = "¡PELEEN!"
				l.TextColor3 = C.Bad
				task.wait(0.9)
				l:Destroy()
			end)
		end
	elseif kind == "NoStamina" then
		if ui.MySt then
			local back = ui.MySt.Parent
			if back and back:IsA("Frame") then
				back.BackgroundColor3 = C.Bad
				task.delay(0.25, function()
					back.BackgroundColor3 = Color3.fromRGB(20, 18, 28)
				end)
			end
		end
	end
end

--------------------------------------------------------------------------------
-- Menú de estilos
--------------------------------------------------------------------------------

local function openStyles(current: string)
	local _, content, close = Theme.Modal("BoxStyles", "🥊  Elige tu estilo de boxeo", UDim2.fromOffset(640, 360), C.Bad)
	local row = Theme.Frame(content, UDim2.fromScale(1, 1), nil, C.Bg, 1)
	local layout = Theme.List(row, 12, true, Enum.HorizontalAlignment.Center)
	layout.VerticalAlignment = Enum.VerticalAlignment.Top
	for i, name in B.StyleOrder do
		local s = B.Styles[name]
		local card = Theme.Frame(row, UDim2.new(1 / 3, -8, 1, 0), nil, C.Panel2)
		card.LayoutOrder = i
		Theme.Corner(card, 12)
		Theme.Stroke(card, if name == current then C.Gold else C.Stroke, 2)
		Theme.Label(card, name, UDim2.new(1, -16, 0, 34), UDim2.fromOffset(8, 10), { Font = Theme.FontHeavy, Max = 24, Color = if name == current then C.Gold else C.Text })
		Theme.Label(card, s.Description, UDim2.new(1, -16, 0, 44), UDim2.fromOffset(8, 46), { Font = Theme.FontBody, Color = C.Muted, Max = 15 })
		local stats = string.format("Pegada  %d%%\nVelocidad  %d%%\nResistencia  %d%%\nContra  x%.1f", math.floor(s.Damage * 100), math.floor(s.Speed * 100), math.floor(100 / s.Stamina), s.Counter)
		Theme.Label(card, stats, UDim2.new(1, -16, 0, 100), UDim2.fromOffset(8, 96), { Font = Theme.Font, Max = 16 })
		Theme.Button(card, if name == current then "Elegido" else "Elegir", UDim2.new(1, -24, 0, 42), UDim2.new(0, 12, 1, -54), if name == current then C.Panel else C.Bad, function()
			Net.Event("BoxStyle"):FireServer(name)
			close()
		end)
	end
end

--------------------------------------------------------------------------------

function Boxing.Start()
	RunService.RenderStepped:Connect(function(dt)
		animateAll(dt)
		-- encarar al rival durante el combate
		if state and state.Mode == "Match" and facing and facing.Parent then
			local root = myRoot()
			local oppRoot = facing:FindFirstChild("HumanoidRootPart") :: BasePart?
			if root and oppRoot and not (state.Me and state.Me.Down) then
				local to = Vector3.new(oppRoot.Position.X - root.Position.X, 0, oppRoot.Position.Z - root.Position.Z)
				if to.Magnitude > 0.2 then
					local goal = CFrame.lookAt(root.Position, root.Position + to)
					root.CFrame = root.CFrame:Lerp(goal, math.min(1, dt * 14))
				end
			end
		end
	end)
	Net.Event("BoxFx").OnClientEvent:Connect(onFx)
	Net.Event("BoxMenu").OnClientEvent:Connect(openStyles)
	Net.Event("BoxState").OnClientEvent:Connect(function(s)
		if not s.Active then
			exit()
			return
		end
		if not state or state.Mode ~= s.Mode or not gui then
			enter(s)
		end
		state = s
		if s.Opp and s.Opp.Model then
			facing = s.Opp.Model
		end
		updateHUD(s)
	end)
	player.CharacterAdded:Connect(function()
		if state then
			exit()
		end
	end)
	local _ = HUD
end

return Boxing
