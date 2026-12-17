-- Boxeo: combates 1v1 por rounds, sparring contra bot y entrenamiento con sacos.
-- Todo el combate se resuelve en el servidor; el cliente solo envía intenciones y anima.

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local DataService = require(script.Parent.DataService)
local ActivityService = require(script.Parent.ActivityService)

local B = Config.Boxing
local BoxingService = {}

local fighters = {} -- [Model] = fighter
local byPlayer = {} -- [Player] = fighter
local rings = {}
local bagHits = {} -- [Player] = { count, since }

local RED = Color3.fromRGB(230, 50, 60)
local BLUE = Color3.fromRGB(50, 110, 240)

local fxEvent = Net.Event("BoxFx")
local stateEvent = Net.Event("BoxState")

--------------------------------------------------------------------------------
-- Utilidades
--------------------------------------------------------------------------------

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

local function styleOf(player: Player?)
	local name = "Fajador"
	if player then
		local profile = DataService.Get(player)
		if profile and B.Styles[profile.BoxStyle] then
			name = profile.BoxStyle
		end
	end
	return B.Styles[name], name
end

local function addGloves(model: Model, color: Color3)
	local gloves = {}
	for _, side in { "Left", "Right" } do
		local hand = model:FindFirstChild(side .. "Hand") or model:FindFirstChild(side .. " Arm")
		if hand and hand:IsA("BasePart") then
			local g = Instance.new("Part")
			g.Name = "BoxingGlove"
			g.Shape = Enum.PartType.Ball
			g.Size = Vector3.new(1.25, 1.25, 1.25)
			g.Color = color
			g.Material = Enum.Material.Leather
			g.CanCollide = false
			g.CanQuery = false
			g.CanTouch = false
			g.Massless = true
			local offset = if hand.Name:find("Arm") then CFrame.new(0, -1, 0) else CFrame.new(0, -0.15, 0)
			g.CFrame = hand.CFrame * offset
			local w = Instance.new("WeldConstraint")
			w.Part0 = hand
			w.Part1 = g
			w.Parent = g
			g.Parent = model
			table.insert(gloves, g)
		end
	end
	return gloves
end

local function setMovement(hum: Humanoid, boxing: boolean)
	if boxing then
		hum.WalkSpeed = 13
		hum.UseJumpPower = false
		hum.JumpHeight = 0
	else
		hum.WalkSpeed = game:GetService("StarterPlayer").CharacterWalkSpeed
		hum.UseJumpPower = false
		hum.JumpHeight = 7.2
		hum.AutoRotate = true
	end
end

local function fx(data)
	fxEvent:FireAllClients(data)
end

local function sendState(f)
	if not f.Player then
		return
	end
	local m = f.Match
	local opp = f.Opponent
	stateEvent:FireClient(f.Player, {
		Active = true,
		Mode = if m then "Match" else "Training",
		Corner = f.Corner,
		Me = {
			Name = f.Name,
			Health = f.Health,
			Stamina = f.Stamina,
			Knockdowns = f.Knockdowns,
			Down = f.Down,
			Combo = f.Combo,
			Style = f.StyleName,
			Counter = f.CounterUntil > os.clock(),
		},
		Opp = if opp
			then {
				Name = opp.Name,
				Health = opp.Health,
				Stamina = opp.Stamina,
				Knockdowns = opp.Knockdowns,
				Down = opp.Down,
				Model = opp.Model,
			}
			else nil,
		Round = if m then m.Round else 0,
		Rounds = B.Rounds,
		TimeLeft = if m then m.TimeLeft else 0,
		Phase = if m then m.Phase else "Training",
		Count = f.Count,
		MashNeeded = f.MashNeeded,
		Mash = f.Mash,
	})
end

local function makeFighter(model: Model, player: Player?, corner: string?)
	local hum = model:FindFirstChildOfClass("Humanoid")
	local root = model:FindFirstChild("HumanoidRootPart")
	if not hum or not root then
		return nil
	end
	local style, styleName = styleOf(player)
	local f = {
		Player = player,
		Model = model,
		Humanoid = hum,
		Root = root,
		Name = if player then player.DisplayName else model.Name,
		Style = style,
		StyleName = styleName,
		Health = B.MaxHealth,
		Stamina = B.MaxStamina,
		Knockdowns = 0,
		BusyUntil = 0,
		Blocking = false,
		IFramesUntil = 0,
		LastDodge = 0,
		DodgeStarted = 0,
		CounterUntil = 0,
		Combo = 0,
		LastHit = 0,
		LastAction = 0,
		DamageDealt = 0,
		Down = false,
		Count = nil,
		MashNeeded = nil,
		Mash = 0,
		Corner = corner,
		Gloves = addGloves(model, if corner == "Blue" then BLUE else RED),
	}
	fighters[model] = f
	if player then
		byPlayer[player] = f
	end
	model:SetAttribute("Boxing", true)
	model:SetAttribute("BoxCorner", corner or "Red")
	setMovement(hum, true)
	return f
end

local function removeFighter(f)
	fighters[f.Model] = nil
	if f.Player then
		byPlayer[f.Player] = nil
		stateEvent:FireClient(f.Player, { Active = false })
	end
	for _, g in f.Gloves do
		g:Destroy()
	end
	if f.Model.Parent then
		f.Model:SetAttribute("Boxing", nil)
		f.Model:SetAttribute("BoxCorner", nil)
		f.Model:SetAttribute("BoxDown", nil)
		f.Model:SetAttribute("BoxBlock", nil)
		if f.Humanoid.Parent then
			setMovement(f.Humanoid, false)
		end
	end
end

--------------------------------------------------------------------------------
-- Rings: anuncios y estado
--------------------------------------------------------------------------------

local function updateBoard(ring)
	local m = ring.Match
	if m then
		local r, b = m.Red, m.Blue
		if m.Phase == "End" then
			ring.Info.Board.Text = ring.Info.Name .. " · Combate terminado"
		else
			ring.Info.Board.Text = string.format("%s  vs  %s · Round %d/%d", r.Name, b.Name, m.Round, B.Rounds)
		end
		return
	end
	local red = if ring.Waiting.Red then ring.Waiting.Red.DisplayName else "—"
	local blue = if ring.Waiting.Blue then ring.Waiting.Blue.DisplayName else "—"
	if ring.Waiting.Red or ring.Waiting.Blue then
		ring.Info.Board.Text = string.format("🔴 %s  ·  🔵 %s\nEsperando rival", red, blue)
	else
		ring.Info.Board.Text = ring.Info.Name .. " · Libre"
	end
end

local function placeInCorner(f, cf: CFrame)
	f.Model:PivotTo(cf)
	f.Root.AssemblyLinearVelocity = Vector3.zero
end

--------------------------------------------------------------------------------
-- Bot de sparring
--------------------------------------------------------------------------------

local function createBot(cf: CFrame): Model?
	local ok, model = pcall(function()
		local desc = Instance.new("HumanoidDescription")
		desc.HeadColor = Color3.fromRGB(90, 90, 100)
		desc.TorsoColor = Color3.fromRGB(240, 190, 50)
		desc.LeftArmColor = Color3.fromRGB(90, 90, 100)
		desc.RightArmColor = Color3.fromRGB(90, 90, 100)
		desc.LeftLegColor = Color3.fromRGB(40, 40, 46)
		desc.RightLegColor = Color3.fromRGB(40, 40, 46)
		return Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15)
	end)
	if not ok or not model then
		warn("[Boxing] no se pudo crear el bot: " .. tostring(model))
		return nil
	end
	model.Name = "Sparring Bot"
	local hum = model:FindFirstChildOfClass("Humanoid")
	if hum then
		hum.DisplayName = "🤖 Sparring"
		hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.Viewer
	end
	model:PivotTo(cf)
	model.Parent = workspace
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	if root then
		pcall(function()
			root:SetNetworkOwner(nil)
		end)
	end
	return model
end

--------------------------------------------------------------------------------
-- Combate
--------------------------------------------------------------------------------

local knockdown -- forward
local endMatch -- forward

local function canAct(f): boolean
	if f.Down then
		return false
	end
	local m = f.Match
	if m and m.Phase ~= "Fight" then
		return false
	end
	return os.clock() >= f.BusyUntil
end

local function bagSwing(bag, dir: Vector3, strength: number)
	local info = bag.Info
	local rest = bag.Rest
	local axis = Vector3.new(0, 1, 0):Cross(dir)
	if axis.Magnitude < 0.01 then
		return
	end
	axis = axis.Unit
	local angle = math.rad(10 + strength * 1.3)
	local pivot = info.Pivot
	local swung = pivot * CFrame.fromAxisAngle(pivot:VectorToObjectSpace(axis), angle) * pivot:Inverse() * rest
	if bag.Tween then
		bag.Tween:Cancel()
	end
	local t1 = TweenService:Create(info.Bag, TweenInfo.new(0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { CFrame = swung })
	bag.Tween = t1
	t1:Play()
	t1.Completed:Once(function(state)
		if state == Enum.PlaybackState.Completed then
			local t2 = TweenService:Create(info.Bag, TweenInfo.new(1.1, Enum.EasingStyle.Elastic, Enum.EasingDirection.Out), { CFrame = rest })
			bag.Tween = t2
			t2:Play()
		end
	end)
end

local function resolvePunch(f, punchName: string)
	local p = B.Punches[punchName]
	if f.Down or not fighters[f.Model] then
		return
	end
	local now = os.clock()
	local look = flat(f.Root.CFrame.LookVector).Unit

	-- Entrenamiento con saco
	if f.Bag then
		local bag = f.Bag
		local to = flat(bag.Info.Bag.Position - f.Root.Position)
		if to.Magnitude <= B.Reach + 1.5 and to.Unit:Dot(look) > 0.2 then
			bagSwing(bag, to.Unit, p.Damage)
			fx({ Kind = "Hit", Target = nil, Position = bag.Info.Bag.Position - to.Unit * 1.4, Damage = math.floor(p.Damage * f.Style.Damage), Punch = punchName, Attacker = f.Model })
			if f.Player then
				local rec = bagHits[f.Player]
				if not rec or now - rec.since > 60 then
					rec = { count = 0, since = now }
					bagHits[f.Player] = rec
				end
				rec.count += 1
				if rec.count <= Config.Rewards.BagHitsPerMinute and rec.count % 5 == 0 then
					DataService.AddCoins(f.Player, Config.Rewards.BagHit * 5)
				end
			end
		end
		return
	end

	local target = f.Opponent
	local m = f.Match
	if not target or not m or m.Phase ~= "Fight" or target.Down then
		return
	end
	local to = flat(target.Root.Position - f.Root.Position)
	local dist = to.Magnitude
	if dist > B.Reach or dist < 0.01 or to.Unit:Dot(look) < 0.35 then
		fx({ Kind = "Whiff", Attacker = f.Model, Punch = punchName })
		f.Combo = 0
		return
	end

	-- esquiva
	if now < target.IFramesUntil then
		local perfect = now - target.DodgeStarted <= B.PerfectDodgeWindow + 0.1
		fx({ Kind = "Dodged", Target = target.Model, Attacker = f.Model, Perfect = perfect })
		f.Combo = 0
		if perfect then
			target.CounterUntil = now + 1.4
			sendState(target)
		end
		return
	end

	local dmg = p.Damage * f.Style.Damage
	-- combo
	if now - f.LastHit <= B.ComboWindow then
		f.Combo += 1
	else
		f.Combo = 1
	end
	f.LastHit = now
	dmg *= 1 + 0.07 * math.min(f.Combo - 1, 6)
	local counter = false
	if f.CounterUntil > now then
		counter = true
		f.CounterUntil = 0
		dmg *= 1 + B.CounterBonus * f.Style.Counter
	end

	local blocked = false
	local targetLook = flat(target.Root.CFrame.LookVector).Unit
	if target.Blocking and targetLook:Dot(-to.Unit) > 0.3 and not counter then
		blocked = true
		local mult = B.BlockDamageMult * target.Style.Block
		if punchName == "Uppercut" then
			mult = math.max(mult, 0.45)
		end
		dmg *= mult
		target.Stamina = math.max(0, target.Stamina - B.BlockStaminaDrain * (if punchName == "Uppercut" then 2 else 1))
		if target.Stamina <= 0 then
			target.Blocking = false
			target.Model:SetAttribute("BoxBlock", nil)
			target.BusyUntil = now + 0.9
			fx({ Kind = "GuardBreak", Target = target.Model })
		end
		f.Combo = 0
	else
		target.BusyUntil = math.max(target.BusyUntil, now + 0.16)
	end

	dmg = math.max(1, math.floor(dmg + 0.5))
	target.Health = math.max(0, target.Health - dmg)
	f.DamageDealt += dmg
	fx({
		Kind = "Hit",
		Target = target.Model,
		Attacker = f.Model,
		Position = target.Root.Position + Vector3.new(0, 1.4, 0) - to.Unit * 0.8,
		Damage = dmg,
		Blocked = blocked,
		Punch = punchName,
		Counter = counter,
		Combo = f.Combo,
	})
	if target.Health <= 0 then
		knockdown(target, f)
	end
	sendState(f)
	sendState(target)
end

local function doPunch(f, punchName: string)
	local p = B.Punches[punchName]
	if not p or not canAct(f) then
		return
	end
	local cost = p.Stamina * f.Style.Stamina
	if f.Stamina < cost then
		if f.Player then
			fxEvent:FireClient(f.Player, { Kind = "NoStamina" })
		end
		return
	end
	local speed = f.Style.Speed
	local now = os.clock()
	f.Stamina -= cost
	f.LastAction = now
	f.Blocking = false
	f.Model:SetAttribute("BoxBlock", nil)
	f.BusyUntil = now + (p.Windup + p.Recovery) / speed
	fx({ Kind = "Punch", Attacker = f.Model, Punch = punchName, Speed = speed })
	task.delay(p.Windup / speed, resolvePunch, f, punchName)
end

local function doDodge(f, dir: Vector3)
	if not canAct(f) then
		return
	end
	local now = os.clock()
	local cd = B.DodgeCooldown / f.Style.Speed
	if now - f.LastDodge < cd or f.Stamina < 8 then
		return
	end
	f.Stamina -= 8
	f.LastDodge = now
	f.DodgeStarted = now
	f.IFramesUntil = now + B.DodgeIFrames
	f.BusyUntil = now + 0.25
	f.Blocking = false
	f.Model:SetAttribute("BoxBlock", nil)
	fx({ Kind = "Dodge", Attacker = f.Model, Direction = dir })
	-- el bot se desplaza desde el servidor; los jugadores lo hacen en su cliente
	if not f.Player then
		f.Root.AssemblyLinearVelocity = dir * 38 + Vector3.new(0, 2, 0)
	end
end

local function setBlock(f, on: boolean)
	if on and not canAct(f) then
		return
	end
	f.Blocking = on
	f.Model:SetAttribute("BoxBlock", if on then true else nil)
end

knockdown = function(f, by)
	local m = f.Match
	if not m or f.Down then
		return
	end
	f.Down = true
	f.Blocking = false
	f.Knockdowns += 1
	f.Model:SetAttribute("BoxDown", true)
	f.Model:SetAttribute("BoxBlock", nil)
	f.Humanoid.WalkSpeed = 0
	fx({ Kind = "Knockdown", Target = f.Model, Count = f.Knockdowns })
	if f.Knockdowns >= B.MaxKnockdowns then
		task.delay(1.5, endMatch, m, by, "TKO")
		return
	end
	m.Phase = "Count"
	f.Count = B.CountSeconds
	f.MashNeeded = B.MashToRise[f.Knockdowns] or 30
	f.Mash = 0
	sendState(f)
	sendState(by)
	task.spawn(function()
		local botRiseAt = if f.Player then nil else (if math.random() < (if f.Knockdowns == 1 then 0.8 else 0.35) then math.random(3, 8) else nil)
		while f.Down and f.Count and f.Count > 0 and m.Phase == "Count" do
			task.wait(1)
			if not f.Down or m.Phase ~= "Count" then
				return
			end
			f.Count -= 1
			fx({ Kind = "Count", Target = f.Model, Count = B.CountSeconds - f.Count })
			if botRiseAt and B.CountSeconds - f.Count >= botRiseAt then
				f.Mash = f.MashNeeded
			end
			if f.Mash >= f.MashNeeded then
				-- se levanta
				f.Down = false
				f.Health = B.RiseHealth[f.Knockdowns] or 10
				f.Count = nil
				f.MashNeeded = nil
				f.BusyUntil = os.clock() + 0.6
				f.Model:SetAttribute("BoxDown", nil)
				f.Humanoid.WalkSpeed = 13
				m.Phase = "Fight"
				fx({ Kind = "Rise", Target = f.Model })
				sendState(f)
				sendState(by)
				return
			end
			sendState(f)
			sendState(by)
		end
		if f.Down and m.Phase == "Count" then
			endMatch(m, by, "KO")
		end
	end)
end

endMatch = function(m, winner, method: string)
	if m.Ended then
		return
	end
	m.Ended = true
	m.Phase = "End"
	local ring = m.Ring
	local loser = if winner == m.Red then m.Blue else m.Red
	for _, f in { m.Red, m.Blue } do
		if f.Player then
			stateEvent:FireClient(f.Player, {
				Active = true,
				Mode = "Match",
				Phase = "End",
				Winner = if winner then winner.Name else nil,
				Method = method,
				Me = { Name = f.Name, Health = f.Health, Stamina = f.Stamina, Knockdowns = f.Knockdowns, Down = f.Down, Combo = 0, Style = f.StyleName },
				Opp = if f.Opponent then { Name = f.Opponent.Name, Health = f.Opponent.Health, Stamina = f.Opponent.Stamina, Knockdowns = f.Opponent.Knockdowns, Model = f.Opponent.Model } else nil,
				Round = m.Round,
				Rounds = B.Rounds,
				TimeLeft = 0,
			})
		end
	end
	fx({ Kind = "Bell", Position = ring.Info.Center })
	updateBoard(ring)

	-- recompensas y estadísticas
	local vsBot = not (m.Red.Player and m.Blue.Player)
	if winner then
		if winner.Player then
			local profile = DataService.Get(winner.Player)
			if profile then
				profile.Boxing.Wins += 1
				if method == "KO" or method == "TKO" then
					profile.Boxing.KOs += 1
				end
			end
			DataService.AddCoins(winner.Player, if vsBot then Config.Rewards.BoxingSparringWin else Config.Rewards.BoxingWin, "Victoria por " .. method)
		end
		if loser and loser.Player then
			local profile = DataService.Get(loser.Player)
			if profile then
				profile.Boxing.Losses += 1
			end
			if not vsBot then
				DataService.AddCoins(loser.Player, Config.Rewards.BoxingLoss, "Buen combate")
			else
				DataService.Touch(loser.Player)
			end
		end
		if not vsBot and loser then
			ActivityService.NotifyAll(string.format("🥊 %s venció a %s por %s en el %s", winner.Name, loser.Name, method, ring.Info.Name), "Event")
		end
	end

	task.delay(4, function()
		for _, f in { m.Red, m.Blue } do
			removeFighter(f)
			if f.Player then
				ActivityService.Clear(f.Player, "Boxing")
				-- solo lo sacamos del ring si sigue dentro (pudo haberse ido de viaje)
				if f.Model.Parent and f.Root.Parent and (flat(f.Root.Position - ring.Info.Center)).Magnitude < 20 then
					placeInCorner(f, CFrame.new(ring.Info.Exit + Vector3.new(math.random(-4, 4), 0, 0)))
				end
			else
				f.Model:Destroy()
			end
		end
		ring.Match = nil
		updateBoard(ring)
	end)
end

local function decision(m)
	local function score(f)
		return f.DamageDealt - f.Knockdowns * 15
	end
	local r, b = score(m.Red), score(m.Blue)
	if math.abs(r - b) < 1 then
		endMatch(m, nil, "Empate")
	else
		endMatch(m, if r > b then m.Red else m.Blue, "Decisión")
	end
end

local function runMatch(m)
	local ring = m.Ring
	for round = 1, B.Rounds do
		if m.Ended then
			return
		end
		m.Round = round
		m.Phase = "Countdown"
		m.TimeLeft = B.RoundTime
		placeInCorner(m.Red, ring.Info.Red)
		placeInCorner(m.Blue, ring.Info.Blue)
		for _, f in { m.Red, m.Blue } do
			f.Stamina = B.MaxStamina
			f.BusyUntil = 0
			f.Combo = 0
			sendState(f)
		end
		updateBoard(ring)
		fx({ Kind = "RoundStart", Round = round, Position = ring.Info.Center, Models = { m.Red.Model, m.Blue.Model } })
		task.wait(B.CountdownTime)
		if m.Ended then
			return
		end
		m.Phase = "Fight"
		fx({ Kind = "Bell", Position = ring.Info.Center })
		local last = os.clock()
		while not m.Ended and m.TimeLeft > 0 do
			task.wait(0.1)
			local now = os.clock()
			local dt = now - last
			last = now
			if m.Phase == "Fight" then
				m.TimeLeft = math.max(0, m.TimeLeft - dt)
			end
			for _, f in { m.Red, m.Blue } do
				local regen = if f.Blocking then B.BlockStaminaRegen else B.StaminaRegen
				if now - f.LastAction > 0.5 and not f.Down then
					f.Stamina = math.min(B.MaxStamina, f.Stamina + regen * dt)
				end
			end
			m.Tick = (m.Tick or 0) + 1
			if m.Tick % 3 == 0 then
				sendState(m.Red)
				sendState(m.Blue)
			end
		end
		if m.Ended then
			return
		end
		-- fin del round
		fx({ Kind = "Bell", Position = ring.Info.Center })
		if round < B.Rounds then
			m.Phase = "Break"
			for _, f in { m.Red, m.Blue } do
				f.Health = math.min(B.MaxHealth, f.Health + (B.MaxHealth - f.Health) * 0.25)
				f.Blocking = false
				f.Model:SetAttribute("BoxBlock", nil)
				sendState(f)
			end
			task.wait(B.BetweenRounds)
		end
	end
	if not m.Ended then
		decision(m)
	end
end

local function botBrain(bot, m)
	local nextThink = 0
	while not m.Ended and bot.Model.Parent do
		task.wait(0.1)
		local opp = bot.Opponent
		if not opp or not opp.Root.Parent then
			break
		end
		local now = os.clock()
		local to = flat(opp.Root.Position - bot.Root.Position)
		local dist = to.Magnitude
		if not bot.Down and m.Phase ~= "End" then
			if dist > 0.1 then
				bot.Root.CFrame = CFrame.lookAt(bot.Root.Position, bot.Root.Position + to.Unit)
			end
			if m.Phase == "Fight" then
				if dist > 4.6 then
					bot.Humanoid:Move(to.Unit)
				elseif dist < 2.8 then
					bot.Humanoid:Move(-to.Unit)
				else
					local side = Vector3.new(-to.Unit.Z, 0, to.Unit.X)
					bot.Humanoid:Move(side * (if math.floor(now / 2) % 2 == 0 then 1 else -1) * 0.6)
				end
				if now >= nextThink then
					nextThink = now + math.random(25, 65) / 100
					-- reaccionar al ataque del rival
					if opp.LastAction > now - 0.25 and opp.BusyUntil > now and math.random() < 0.35 then
						if math.random() < 0.45 then
							doDodge(bot, Vector3.new(-to.Unit.Z, 0, to.Unit.X) * (if math.random() < 0.5 then 1 else -1))
						else
							setBlock(bot, true)
							task.delay(0.6, function()
								setBlock(bot, false)
							end)
						end
					elseif dist <= B.Reach - 0.6 and bot.Stamina > 25 and not bot.Blocking then
						local r = math.random()
						local punch = if r < 0.45 then "Jab" elseif r < 0.75 then "Cross" elseif r < 0.92 then "Hook" else "Uppercut"
						doPunch(bot, punch)
					end
				end
			else
				bot.Humanoid:Move(Vector3.zero)
			end
		else
			bot.Humanoid:Move(Vector3.zero)
		end
	end
end

local function startMatch(ring, redPlayer: Player, bluePlayer: Player?)
	local info = ring.Info
	local redChar = redPlayer.Character
	if not redChar then
		return
	end
	local blueModel: Model?
	if bluePlayer then
		blueModel = bluePlayer.Character
	else
		blueModel = createBot(info.Blue)
	end
	if not blueModel then
		return
	end
	ring.Waiting.Red = nil
	ring.Waiting.Blue = nil
	local red = makeFighter(redChar, redPlayer, "Red")
	local blue = makeFighter(blueModel, bluePlayer, "Blue")
	if not red or not blue then
		if red then
			removeFighter(red)
		end
		if blue then
			removeFighter(blue)
		end
		if not bluePlayer then
			blueModel:Destroy()
		end
		return
	end
	if not bluePlayer then
		blue.Name = "Sparring"
		blue.Style = B.Styles.Estilista
		blue.StyleName = "Estilista"
		blue.Humanoid.AutoRotate = false
	end
	red.Opponent = blue
	blue.Opponent = red
	local m = { Ring = ring, Red = red, Blue = blue, Round = 0, Phase = "Countdown", TimeLeft = B.RoundTime, Ended = false }
	red.Match = m
	blue.Match = m
	ring.Match = m
	local function forfeit(f)
		return function()
			if not m.Ended then
				endMatch(m, f.Opponent, "Abandono")
			end
		end
	end
	ActivityService.Set(redPlayer, "Boxing", forfeit(red))
	if bluePlayer then
		ActivityService.Set(bluePlayer, "Boxing", forfeit(blue))
	end
	for _, f in { red, blue } do
		f.Humanoid.Died:Once(function()
			if not m.Ended then
				endMatch(m, f.Opponent, "Abandono")
			end
		end)
	end
	updateBoard(ring)
	task.spawn(runMatch, m)
	if not bluePlayer then
		task.spawn(botBrain, blue, m)
	end
end

local function joinCorner(ring, player: Player, corner: string)
	if ring.Match then
		ActivityService.Notify(player, "Ese ring está ocupado. ¡Mira la pelea desde las gradas!")
		return
	end
	if ring.Waiting[corner] == player then
		return
	end
	if ring.Waiting[corner] then
		ActivityService.Notify(player, "Esa esquina ya está ocupada.")
		return
	end
	local other = if corner == "Red" then "Blue" else "Red"
	if ring.Waiting[other] == player then
		ring.Waiting[other] = nil
	end
	ActivityService.Leave(player)
	ring.Waiting[corner] = player
	ActivityService.Set(player, "BoxQueue", function()
		if ring.Waiting[corner] == player then
			ring.Waiting[corner] = nil
			updateBoard(ring)
		end
	end)
	updateBoard(ring)
	if ring.Waiting.Red and ring.Waiting.Blue then
		local r, b = ring.Waiting.Red, ring.Waiting.Blue
		ActivityService.Clear(r)
		ActivityService.Clear(b)
		startMatch(ring, r, b)
	else
		ActivityService.Notify(player, "Esperando rival... o pulsa [G] en el poste amarillo para hacer sparring.")
	end
end

--------------------------------------------------------------------------------
-- Entrenamiento con saco
--------------------------------------------------------------------------------

local function startTraining(player: Player, bag)
	if bag.User and bag.User ~= player then
		ActivityService.Notify(player, "Ese saco está ocupado.")
		return
	end
	local char = player.Character
	if not char or byPlayer[player] then
		return
	end
	ActivityService.Leave(player)
	local f = makeFighter(char, player, "Red")
	if not f then
		return
	end
	f.Bag = bag
	bag.User = player
	local function stop()
		if byPlayer[player] == f then
			removeFighter(f)
		end
		if bag.User == player then
			bag.User = nil
		end
	end
	f.StopTraining = stop
	ActivityService.Set(player, "Training", stop)
	-- colocar frente al saco
	local bagPos = bag.Info.Bag.Position
	local standPos = Vector3.new(bagPos.X, f.Root.Position.Y, bagPos.Z + 4.2)
	f.Model:PivotTo(CFrame.lookAt(standPos, Vector3.new(bagPos.X, standPos.Y, bagPos.Z)))
	sendState(f)
	task.spawn(function()
		while byPlayer[player] == f do
			task.wait(0.25)
			local now = os.clock()
			if now - f.LastAction > 0.5 then
				f.Stamina = math.min(B.MaxStamina, f.Stamina + B.StaminaRegen * 0.25)
			end
			sendState(f)
			if not f.Root.Parent or (flat(f.Root.Position - bagPos)).Magnitude > 14 then
				ActivityService.Leave(player)
				break
			end
		end
	end)
end

--------------------------------------------------------------------------------
-- Tablón de campeones
--------------------------------------------------------------------------------

local leaderboardFrame: Frame? = nil
local function refreshLeaderboard()
	if not leaderboardFrame then
		return
	end
	for _, c in leaderboardFrame:GetChildren() do
		c:Destroy()
	end
	local title = Instance.new("TextLabel")
	title.Size = UDim2.fromScale(1, 0.16)
	title.BackgroundTransparency = 1
	title.Text = "🏆 CAMPEONES DEL SERVIDOR"
	title.TextScaled = true
	title.Font = Enum.Font.GothamBlack
	title.TextColor3 = Color3.fromRGB(255, 210, 90)
	title.Parent = leaderboardFrame
	local list = {}
	for _, p in Players:GetPlayers() do
		local profile = DataService.Get(p)
		if profile then
			table.insert(list, { Name = p.DisplayName, Wins = profile.Boxing.Wins, KOs = profile.Boxing.KOs })
		end
	end
	table.sort(list, function(a, b)
		return a.Wins > b.Wins
	end)
	for i = 1, math.min(8, #list) do
		local e = list[i]
		local row = Instance.new("TextLabel")
		row.Size = UDim2.fromScale(0.92, 0.09)
		row.Position = UDim2.fromScale(0.04, 0.18 + (i - 1) * 0.1)
		row.BackgroundTransparency = 1
		row.TextXAlignment = Enum.TextXAlignment.Left
		row.Text = string.format("%d. %s — %d victorias · %d KO", i, e.Name, e.Wins, e.KOs)
		row.TextScaled = true
		row.Font = Enum.Font.GothamBold
		row.TextColor3 = if i == 1 then Color3.fromRGB(255, 220, 120) else Color3.fromRGB(230, 230, 236)
		row.Parent = leaderboardFrame
	end
end

--------------------------------------------------------------------------------
-- Arranque
--------------------------------------------------------------------------------

function BoxingService.Start(gymInfo)
	leaderboardFrame = gymInfo.Leaderboard
	refreshLeaderboard()
	DataService.OnChanged(function()
		refreshLeaderboard()
	end)
	Players.PlayerRemoving:Connect(function(p)
		bagHits[p] = nil
		task.defer(refreshLeaderboard)
	end)

	for _, info in gymInfo.Rings do
		local ring = { Info = info, Waiting = { Red = nil, Blue = nil }, Match = nil }
		table.insert(rings, ring)
		info.RedPrompt.Triggered:Connect(function(player)
			joinCorner(ring, player, "Red")
		end)
		info.BluePrompt.Triggered:Connect(function(player)
			joinCorner(ring, player, "Blue")
		end)
		info.SparPrompt.Triggered:Connect(function(player)
			if ring.Match then
				ActivityService.Notify(player, "Ese ring está ocupado.")
				return
			end
			local waitingOther = (ring.Waiting.Red and ring.Waiting.Red ~= player) or (ring.Waiting.Blue and ring.Waiting.Blue ~= player)
			if waitingOther then
				ActivityService.Notify(player, "Alguien espera rival en este ring: ¡únete a la otra esquina!")
				return
			end
			ActivityService.Leave(player)
			ring.Waiting.Red = nil
			ring.Waiting.Blue = nil
			startMatch(ring, player, nil)
		end)
		updateBoard(ring)
	end

	for _, info in gymInfo.Bags do
		local bag = { Info = info, Rest = info.Bag.CFrame, User = nil, Tween = nil }
		info.Prompt.Triggered:Connect(function(player)
			startTraining(player, bag)
		end)
	end

	gymInfo.StylePrompt.Triggered:Connect(function(player)
		local profile = DataService.Get(player)
		Net.Event("BoxMenu"):FireClient(player, if profile then profile.BoxStyle else "Fajador")
	end)
	Net.Event("BoxStyle").OnServerEvent:Connect(function(player, styleName)
		if typeof(styleName) ~= "string" or not B.Styles[styleName] then
			return
		end
		if byPlayer[player] then
			ActivityService.Notify(player, "No puedes cambiar de estilo en pleno combate.", "Error")
			return
		end
		local profile = DataService.Get(player)
		if profile then
			profile.BoxStyle = styleName
			DataService.Touch(player)
			ActivityService.Notify(player, "Estilo elegido: " .. styleName, "Success")
		end
	end)

	Net.Event("BoxInput").OnServerEvent:Connect(function(player, action, arg)
		local f = byPlayer[player]
		if not f or typeof(action) ~= "string" then
			return
		end
		if action == "Punch" then
			if typeof(arg) == "string" and B.Punches[arg] then
				doPunch(f, arg)
			end
		elseif action == "Block" then
			setBlock(f, arg == true)
		elseif action == "Dodge" then
			if typeof(arg) == "Vector3" and arg.Magnitude > 0 then
				doDodge(f, flat(arg).Unit)
			end
		elseif action == "Mash" then
			if f.Down and f.MashNeeded then
				f.Mash = math.min(f.Mash + 1, f.MashNeeded)
			end
		elseif action == "Exit" then
			if f.Bag then
				ActivityService.Leave(player)
			end
		end
	end)
end

return BoxingService
