-- Ruleta de Plomo (cliente): cámara de mesa, interfaz de partida y animación de la escopeta.

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local Theme = require(script.Parent.Parent.UI.Theme)
local HUD = require(script.Parent.HUD)
local Effects = require(script.Parent.Effects)

local C = Theme.Colors
local player = Players.LocalPlayer
local Roulette = {}

local actionEvent = Net.Event("RouletteAction")
local RED = Color3.fromRGB(220, 40, 50)
local BLUE = Color3.fromRGB(60, 120, 230)
local ICONS = { Lupa = "🔍", Palanca = "🔧", Sierra = "🪚", Esposas = "⛓", Vendaje = "🩹", Sonar = "📡" }

local gui: ScreenGui? = nil
local ui: { [string]: any } = {}
local tableCam: CFrame? = nil
local camConn: RBXScriptConnection? = nil
local lastState = nil

--------------------------------------------------------------------------------
-- Cámara
--------------------------------------------------------------------------------

local function lockCamera(cf: CFrame?)
	tableCam = cf
	local cam = workspace.CurrentCamera
	if cf then
		cam.CameraType = Enum.CameraType.Scriptable
		if not camConn then
			camConn = RunService.RenderStepped:Connect(function()
				if tableCam then
					local m = game:GetService("UserInputService"):GetMouseLocation()
					local vp = cam.ViewportSize
					local dx = (m.X / vp.X - 0.5) * 2
					local dy = (m.Y / vp.Y - 0.5) * 2
					local goal = tableCam * CFrame.Angles(-dy * 0.06, -dx * 0.1, 0)
					cam.CFrame = cam.CFrame:Lerp(goal, 0.12)
				end
			end)
		end
	else
		if camConn then
			camConn:Disconnect()
			camConn = nil
		end
		cam.CameraType = Enum.CameraType.Custom
	end
end

--------------------------------------------------------------------------------
-- Interfaz
--------------------------------------------------------------------------------

local function closeUI()
	if gui then
		gui:Destroy()
		gui = nil
	end
	ui = {}
end

local function message(text: string, color: Color3?, big: boolean?)
	if not gui then
		return
	end
	local l = ui.Message :: TextLabel
	l.Text = text
	l.TextColor3 = color or C.Text
	l.TextTransparency = 0
	l.TextStrokeTransparency = 0.3
	local s = l:FindFirstChildOfClass("UIScale") or Instance.new("UIScale")
	s.Parent = l
	s.Scale = if big then 1.6 else 1.15
	TweenService:Create(s, TweenInfo.new(0.25, Enum.EasingStyle.Back), { Scale = 1 }):Play()
end

local function lobbyUI(d)
	closeUI()
	local lg = Theme.Screen("RouletteUI", 12)
	gui = lg
	local panel = Theme.Panel(lg, UDim2.fromOffset(440, 330), UDim2.new(0.5, 0, 1, -190))
	Theme.Label(panel, "🔴 RULETA DE PLOMO · Mesa " .. d.Table, UDim2.new(1, -24, 0, 34), UDim2.fromOffset(12, 10), { Font = Theme.FontHeavy, Color = RED, Max = 22 })
	local body = Theme.Frame(panel, UDim2.new(1, -24, 1, -56), UDim2.fromOffset(12, 50), C.Bg, 1)
	Theme.List(body, 8)
	local order = 0
	local function add(inst: GuiObject)
		order += 1
		inst.LayoutOrder = order
	end
	if d.Opponent then
		add(Theme.Label(body, "Rival: " .. d.Opponent, UDim2.new(1, 0, 0, 26), nil, { Font = Theme.Font, Max = 18 }))
		if d.Challenge then
			add(Theme.Button(body, "✔ Aceptar desafío (" .. d.Challenge .. " 🪙 cada uno)", UDim2.new(1, 0, 0, 48), nil, C.Good, function()
				actionEvent:FireServer("Accept")
			end))
		elseif d.Pending then
			add(Theme.Label(body, "Desafío enviado (" .. d.Pending .. " 🪙). Esperando respuesta...", UDim2.new(1, 0, 0, 30), nil, { Font = Theme.FontBody, Color = C.Muted, Max = 16 }))
		end
		local row = Theme.Frame(body, UDim2.new(1, 0, 0, 48), nil, C.Bg, 1)
		add(row)
		Theme.List(row, 8, true)
		for i, w in d.Wagers do
			local b = Theme.Button(row, "Desafiar · " .. (if w == 0 then "sin apuesta" else w .. " 🪙"), UDim2.new(1 / #d.Wagers, -6, 1, 0), nil, RED, function()
				actionEvent:FireServer("Challenge", w)
			end)
			b.LayoutOrder = i
		end
	else
		add(Theme.Label(body, "Nadie al otro lado... salvo El Tasador.", UDim2.new(1, 0, 0, 26), nil, { Font = Theme.FontBody, Color = C.Muted, Max = 16 }))
		add(Theme.Button(body, string.format("Jugar contra la casa · entrada %d 🪙 · premio %d 🪙", d.HouseEntry, d.HousePrize), UDim2.new(1, 0, 0, 56), nil, RED, function()
			actionEvent:FireServer("VsHouse")
		end))
		add(Theme.Label(body, "O espera a que otro jugador se siente enfrente para desafiarlo.", UDim2.new(1, 0, 0, 36), nil, { Font = Theme.FontBody, Color = C.Muted, Max = 15 }))
	end
	add(Theme.Button(body, "Levantarse", UDim2.new(1, 0, 0, 40), nil, C.Panel2, function()
		actionEvent:FireServer("Leave")
	end))
end

local function gameUI()
	closeUI()
	local g = Theme.Screen("RouletteUI", 12)
	gui = g
	-- marcador superior
	local top = Theme.Frame(g, UDim2.new(0.8, 0, 0, 92), UDim2.new(0.1, 0, 0, 14), C.Bg, 1)
	local function side(x: number, align: Enum.TextXAlignment)
		local box = Theme.Frame(top, UDim2.new(0.36, 0, 1, 0), UDim2.fromScale(x, 0), C.Panel, 0.15)
		Theme.Corner(box, 12)
		local stroke = Theme.Stroke(box, C.Stroke, 2)
		local name = Theme.Label(box, "", UDim2.new(1, -20, 0, 28), UDim2.fromOffset(10, 6), { Font = Theme.FontHeavy, AlignX = align, Max = 20 })
		local lives = Theme.Label(box, "", UDim2.new(1, -20, 0, 30), UDim2.fromOffset(10, 34), { Font = Theme.FontHeavy, AlignX = align, Color = C.Gold, Max = 26 })
		local items = Theme.Label(box, "", UDim2.new(1, -20, 0, 22), UDim2.fromOffset(10, 64), { Font = Theme.FontBody, AlignX = align, Color = C.Muted, Max = 18 })
		return { Box = box, Stroke = stroke, Name = name, Lives = lives, Items = items }
	end
	ui.Me = side(0, Enum.TextXAlignment.Left)
	ui.Opp = side(0.64, Enum.TextXAlignment.Right)
	local mid = Theme.Frame(top, UDim2.new(0.26, -16, 1, 0), UDim2.new(0.37, 8, 0, 0), C.Panel, 0.15)
	Theme.Corner(mid, 12)
	ui.Round = Theme.Label(mid, "", UDim2.new(1, 0, 0, 26), UDim2.fromOffset(0, 6), { Font = Theme.FontHeavy, Color = RED, Max = 20 })
	ui.Turn = Theme.Label(mid, "", UDim2.new(1, -10, 0, 24), UDim2.fromOffset(5, 34), { Font = Theme.Font, Max = 16 })
	ui.Shells = Theme.Label(mid, "", UDim2.new(1, -10, 0, 22), UDim2.fromOffset(5, 62), { Font = Theme.FontBody, Color = C.Muted, Max = 15 })

	ui.Message = Theme.Label(g, "", UDim2.fromOffset(700, 50), UDim2.new(0.5, -350, 0.42, 0), { Font = Theme.FontHeavy, Stroke = true, Max = 34 })
	ui.Shelf = Theme.Frame(g, UDim2.fromOffset(600, 70), UDim2.new(0.5, -300, 0.5, 0), C.Bg, 1)
	Theme.List(ui.Shelf, 8, true, Enum.HorizontalAlignment.Center)

	-- objetos y acciones (abajo)
	local bottom = Theme.Frame(g, UDim2.new(0, 760, 0, 150), UDim2.new(0.5, -380, 1, -166), C.Panel, 0.12)
	Theme.Corner(bottom, 14)
	Theme.Stroke(bottom, RED, 2, 0.4)
	ui.ItemRow = Theme.Frame(bottom, UDim2.new(1, -20, 0, 60), UDim2.fromOffset(10, 10), C.Bg, 1)
	Theme.List(ui.ItemRow, 8, true)
	ui.ItemTip = Theme.Label(bottom, "Usa tus objetos antes de disparar.", UDim2.new(1, -20, 0, 20), UDim2.fromOffset(10, 72), { Font = Theme.FontBody, Color = C.Muted, Max = 14, AlignX = Enum.TextXAlignment.Left })
	ui.ShootSelf = Theme.Button(bottom, "🔫 Dispararme", UDim2.new(0.33, -14, 0, 46), UDim2.new(0, 10, 1, -56), Color3.fromRGB(90, 40, 46), function()
		actionEvent:FireServer("Shoot", "Self")
	end)
	ui.ShootOpp = Theme.Button(bottom, "🎯 Disparar al rival", UDim2.new(0.42, -14, 0, 46), UDim2.new(0.33, 4, 1, -56), RED, function()
		actionEvent:FireServer("Shoot", "Opponent")
	end)
	Theme.Button(bottom, "Rendirse", UDim2.new(0.25, -10, 0, 46), UDim2.new(0.75, 0, 1, -56), C.Panel2, function()
		actionEvent:FireServer("Leave")
	end)
end

local function updateGame(s)
	if not gui or not ui.Me then
		return
	end
	lastState = s
	local me = s.MySide
	local opp = if me == 1 then 2 else 1
	local function lives(n: number, max: number): string
		return string.rep("⚡", n) .. string.rep("·", math.max(0, max - n))
	end
	ui.Me.Name.Text = s.Names[me] .. "  " .. string.rep("●", s.RoundWins[me])
	ui.Opp.Name.Text = string.rep("●", s.RoundWins[opp]) .. "  " .. s.Names[opp]
	ui.Me.Lives.Text = lives(s.Lives[me], s.MaxLives) .. (if s.Cuffed[me] then "  ⛓" else "")
	ui.Opp.Lives.Text = (if s.Cuffed[opp] then "⛓  " else "") .. lives(s.Lives[opp], s.MaxLives)
	local oppItems = {}
	for _, it in s.Items[opp] do
		table.insert(oppItems, ICONS[it] or "?")
	end
	ui.Opp.Items.Text = table.concat(oppItems, " ")
	ui.Me.Items.Text = ""
	local myTurn = s.Turn == me and not s.Busy
	ui.Me.Stroke.Color = if s.Turn == me then C.Gold else C.Stroke
	ui.Opp.Stroke.Color = if s.Turn == opp then C.Gold else C.Stroke
	ui.Round.Text = "ROUND " .. s.Round
	ui.Turn.Text = if s.Busy then "..." elseif myTurn then ("Tu turno · " .. s.TimeLeft .. "s") else ("Turno de " .. s.Names[opp])
	ui.Shells.Text = s.ShellsLeft .. " cartuchos en la recámara" .. (if s.Saw then " · 🪚 x2" else "")
	Theme.SetEnabled(ui.ShootSelf, myTurn)
	Theme.SetEnabled(ui.ShootOpp, myTurn)
	ui.ShootOpp.Text = "🎯 Disparar a " .. s.Names[opp]
	for _, c in ui.ItemRow:GetChildren() do
		if c:IsA("GuiButton") then
			c:Destroy()
		end
	end
	for i, it in s.Items[me] do
		local b = Theme.Button(ui.ItemRow, (ICONS[it] or "?") .. " " .. it, UDim2.fromOffset(118, 56), nil, C.Panel2, function()
			actionEvent:FireServer("Item", i)
		end)
		b.LayoutOrder = i
		Theme.SetEnabled(b, myTurn)
		b.MouseEnter:Connect(function()
			ui.ItemTip.Text = it .. ": " .. (s.ItemInfo[it] or "")
		end)
	end
end

local function showShells(live: number, blank: number, visual: { boolean })
	if not ui.Shelf then
		return
	end
	for _, c in ui.Shelf:GetChildren() do
		if c:IsA("Frame") then
			c:Destroy()
		end
	end
	for i, isLive in visual do
		local shell = Theme.Frame(ui.Shelf, UDim2.fromOffset(26, 62), nil, if isLive then RED else BLUE)
		shell.LayoutOrder = i
		Theme.Corner(shell, 8)
		local cap = Theme.Frame(shell, UDim2.new(1, 0, 0, 14), UDim2.new(0, 0, 1, -14), Color3.fromRGB(200, 170, 80))
		Theme.Corner(cap, 4)
		local s = Instance.new("UIScale")
		s.Scale = 0
		s.Parent = shell
		task.delay(i * 0.08, function()
			TweenService:Create(s, TweenInfo.new(0.25, Enum.EasingStyle.Back), { Scale = 1 }):Play()
		end)
	end
	message(string.format("%d reales · %d de fogueo", live, blank), C.Text)
	Theme.PlaySound(Config.Sounds.ShellClick, 0.6)
	task.delay(3, function()
		if ui.Shelf then
			for _, c in ui.Shelf:GetChildren() do
				if c:IsA("Frame") then
					c:Destroy()
				end
			end
		end
	end)
end

--------------------------------------------------------------------------------
-- Escopeta (animación local)
--------------------------------------------------------------------------------

local gunRest = {} -- [Model] = CFrame
local function animateGun(d)
	local gun = d.Gun :: Model?
	if not gun or not gun.Parent then
		return
	end
	if not gunRest[gun] then
		gunRest[gun] = gun:GetPivot()
	end
	local rest = gunRest[gun]
	local myRoot = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	local near = myRoot and (myRoot.Position - d.Center).Magnitude < 60
	if not near then
		return
	end
	local cv = Instance.new("CFrameValue")
	cv.Value = gun:GetPivot()
	local conn = cv.Changed:Connect(function(v)
		gun:PivotTo(v)
	end)
	if d.Phase == "Aim" then
		local holdPos = d.From:Lerp(d.Center + Vector3.new(0, 1.8, 0), 0.55)
		local aimAt = if (d.To - d.From).Magnitude < 0.5 then d.From + Vector3.new(0, 0.6, 0) else d.To
		local goal: CFrame
		if (d.To - d.From).Magnitude < 0.5 then
			-- apuntarse a sí mismo: el cañón gira hacia la cara
			goal = CFrame.lookAt(d.From + (d.Center - d.From).Unit * 3.2 + Vector3.new(0, 0.4, 0), aimAt)
		else
			goal = CFrame.lookAt(holdPos, aimAt)
		end
		TweenService:Create(cv, TweenInfo.new(0.9, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), { Value = goal }):Play()
		task.delay(1, function()
			conn:Disconnect()
			cv:Destroy()
		end)
	elseif d.Phase == "Fire" then
		conn:Disconnect()
		cv:Destroy()
		local muzzle = gun:FindFirstChild("Muzzle", true)
		if d.Live then
			if muzzle then
				Effects.Burst((muzzle :: BasePart).Position, Color3.fromRGB(255, 180, 80), 30, 1.5)
				local flash = muzzle:FindFirstChild("Flash") :: PointLight?
				if flash then
					flash.Brightness = 8
					TweenService:Create(flash, TweenInfo.new(0.4), { Brightness = 0 }):Play()
				end
			end
			Theme.PlaySound(Config.Sounds.Shotgun, 0.9)
			Effects.Shake(3)
			if d.TargetPlayer == player then
				Effects.Flash(Color3.fromRGB(255, 255, 255), 1, 1.2)
				task.delay(0.15, function()
					Effects.Flash(Color3.fromRGB(160, 0, 0), 0.8, 1.6)
				end)
			end
		else
			Theme.PlaySound(Config.Sounds.ShellClick, 0.8)
		end
		-- volver a la mesa
		task.delay(if d.Live then 1.4 else 0.8, function()
			local back = Instance.new("CFrameValue")
			back.Value = gun:GetPivot()
			local c2 = back.Changed:Connect(function(v)
				gun:PivotTo(v)
			end)
			local tw = TweenService:Create(back, TweenInfo.new(0.7, Enum.EasingStyle.Quad), { Value = rest })
			tw:Play()
			tw.Completed:Wait()
			c2:Disconnect()
			back:Destroy()
		end)
	end
end

--------------------------------------------------------------------------------

local function onState(d)
	local kind = d.Kind
	if kind == "World" then
		animateGun(d)
		return
	end
	if kind == "Lobby" then
		lockCamera(d.Camera)
		lobbyUI(d)
	elseif kind == "Closed" then
		lockCamera(nil)
		closeUI()
	elseif kind == "Start" then
		lockCamera(d.Camera)
		gameUI()
		message(if d.VsHouse then "El Tasador te observa en silencio..." else (d.Names[1] .. " vs " .. d.Names[2]), RED, true)
	elseif kind == "State" then
		if not ui.Me then
			gameUI()
		end
		updateGame(d)
	elseif kind == "Round" then
		message("ROUND " .. d.Round .. " · " .. d.Lives .. " vidas", RED, true)
	elseif kind == "Load" then
		showShells(d.Live, d.Blank, d.Visual)
		if #d.Dealt > 0 then
			local names = {}
			for _, it in d.Dealt do
				table.insert(names, (ICONS[it] or "") .. " " .. it)
			end
			HUD.Toast("Recibes: " .. table.concat(names, ", "), "Info")
		end
	elseif kind == "Item" then
		local s = lastState
		local who = if s and s.Names then s.Names[d.Side] else "?"
		local text = who .. " usa " .. (ICONS[d.Item] or "") .. " " .. d.Item
		if d.Item == "Palanca" then
			text ..= " · expulsa un cartucho " .. (if d.Ejected then "REAL" else "de FOGUEO")
		end
		message(text, if d.Ejected then RED else C.Text)
	elseif kind == "Peek" then
		message("🔍 El cartucho actual es " .. (if d.Live then "REAL" else "de FOGUEO"), if d.Live then RED else BLUE, true)
	elseif kind == "Sonar" then
		message("📡 El cartucho nº" .. d.Position .. " es " .. (if d.Live then "REAL" else "de FOGUEO"), if d.Live then RED else BLUE, true)
	elseif kind == "Aim" then
		local s = lastState
		if s then
			local shooter = s.Names[d.Shooter]
			local target = if d.Shooter == d.Target then "a sí mismo" else ("a " .. s.Names[d.Target])
			message(shooter .. " apunta " .. target .. "...", C.Muted)
		end
	elseif kind == "Shot" then
		if d.Live then
			message("💥 ¡BANG! " .. (if d.Damage > 1 then "(-" .. d.Damage .. ")" else ""), RED, true)
		else
			message("*clic* ...fogueo", BLUE, true)
		end
	elseif kind == "Skip" then
		local s = lastState
		message((if s then s.Names[d.Side] else "?") .. " está esposado y pierde el turno", C.Gold)
	elseif kind == "RoundEnd" then
		local s = lastState
		message((if s then s.Names[d.Winner] else "?") .. " gana el round", C.Gold, true)
	elseif kind == "GameEnd" then
		local s = lastState
		local won = s and s.MySide == d.Winner
		message(if won then "🏆 SOBREVIVISTE" else "💀 LA CASA SIEMPRE COBRA", if won then C.Gold else RED, true)
		if d.Reason == "Abandono" and not won then
			message("Abandonaste la mesa", C.Muted)
		end
	end
end

function Roulette.Start()
	Net.Event("RouletteState").OnClientEvent:Connect(onState)
	player.CharacterAdded:Connect(function()
		lockCamera(nil)
		closeUI()
	end)
end

return Roulette
