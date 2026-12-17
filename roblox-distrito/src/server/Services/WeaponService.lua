-- Zona de Tiro: armas (Tools), disparos validados en el servidor, arena La Jaula y desafío de dianas.

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local Build = require(script.Parent.Parent.World.Build)
local DataService = require(script.Parent.DataService)
local ActivityService = require(script.Parent.ActivityService)

local WeaponService = {}

local W = Config.Weapons
local fxEvent = Net.Event("WeaponFx")
local arenaEvent = Net.Event("ArenaEvent")
local rangeEvent = Net.Event("RangeEvent")

local lastFire = {} -- [Player] = { [weapon] = time }
local inArena = {} -- [Player] = { Weapon = string, Streak = number }
local rangeSessions = {} -- [Player] = session
local arenaInfo
local laneBusy = {} -- [laneIndex] = Player
local laneRecords = {} -- [laneIndex] = { Name, Score }

--------------------------------------------------------------------------------
-- Modelos de armas
--------------------------------------------------------------------------------

local function makeTool(name: string): Tool
	local def = W[name]
	local tool = Instance.new("Tool")
	tool.Name = def.Display
	tool.CanBeDropped = false
	tool.RequiresHandle = true
	tool.ToolTip = def.Display
	tool:SetAttribute("Weapon", name)
	tool:SetAttribute("Ammo", def.Mag)
	tool:SetAttribute("MaxAmmo", def.Mag)
	tool:SetAttribute("Reloading", false)

	local length = if name == "Rifle" then 3.6 elseif name == "Escopeta" then 3 elseif name == "Subfusil" then 2.2 else 1.3
	local body = Color3.fromRGB(36, 36, 42)
	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = Vector3.new(0.32, 0.5, length * 0.55)
	handle.Color = body
	handle.Material = Enum.Material.Metal
	handle.CanCollide = false
	handle.Massless = true
	handle.Parent = tool
	tool.Grip = CFrame.new(0, -0.45, handle.Size.Z * 0.25)

	local function piece(pname: string, size: Vector3, offset: CFrame, color: Color3, mat: Enum.Material, shape: Enum.PartType?)
		local p = Instance.new("Part")
		p.Name = pname
		p.Size = size
		if shape then
			p.Shape = shape
		end
		p.Color = color
		p.Material = mat
		p.CanCollide = false
		p.CanQuery = false
		p.Massless = true
		p.CFrame = handle.CFrame * offset
		local w = Instance.new("WeldConstraint")
		w.Part0 = handle
		w.Part1 = p
		w.Parent = p
		p.Parent = tool
		return p
	end
	local half = handle.Size.Z / 2
	local barrelLen = length * 0.5
	piece("Barrel", Vector3.new(barrelLen, 0.18, 0.18), CFrame.new(0, 0.08, -half - barrelLen / 2) * CFrame.Angles(0, math.rad(90), 0), Color3.fromRGB(22, 22, 26), Enum.Material.Metal, Enum.PartType.Cylinder)
	piece("Grip", Vector3.new(0.26, 0.7, 0.34), CFrame.new(0, -0.5, half * 0.5) * CFrame.Angles(math.rad(-15), 0, 0), Color3.fromRGB(50, 40, 34), Enum.Material.Wood)
	piece("Accent", Vector3.new(0.34, 0.08, handle.Size.Z * 0.9), CFrame.new(0, 0.1, 0), def.Color, Enum.Material.Neon)
	if name ~= "Pistola" then
		piece("Stock", Vector3.new(0.26, 0.42, length * 0.35), CFrame.new(0, -0.08, half + length * 0.17), body, Enum.Material.Metal)
		piece("Mag", Vector3.new(0.22, 0.6, 0.32), CFrame.new(0, -0.5, -half * 0.3), body, Enum.Material.Metal)
	end
	if name == "Rifle" then
		piece("Scope", Vector3.new(1.2, 0.22, 0.22), CFrame.new(0, 0.42, 0) * CFrame.Angles(0, math.rad(90), 0), Color3.fromRGB(20, 20, 24), Enum.Material.Metal, Enum.PartType.Cylinder)
	end
	if name == "Escopeta" then
		piece("Pump", Vector3.new(0.3, 0.28, 0.7), CFrame.new(0, -0.12, -half - 0.4), Color3.fromRGB(90, 60, 36), Enum.Material.Wood)
	end
	local muzzle = Instance.new("Attachment")
	muzzle.Name = "Muzzle"
	muzzle.Position = Vector3.new(0, 0.08, -half - barrelLen)
	muzzle.Parent = handle
	return tool
end

local function clearWeapons(player: Player)
	local function strip(container: Instance?)
		if not container then
			return
		end
		for _, t in container:GetChildren() do
			if t:IsA("Tool") and t:GetAttribute("Weapon") then
				t:Destroy()
			end
		end
	end
	strip(player:FindFirstChild("Backpack"))
	strip(player.Character)
end

local function giveWeapons(player: Player, names: { string })
	clearWeapons(player)
	local backpack = player:FindFirstChild("Backpack")
	if not backpack then
		return
	end
	for _, n in names do
		makeTool(n).Parent = backpack
	end
	-- equipar el primero
	local hum = ActivityService.Humanoid(player)
	local first = backpack:FindFirstChild(W[names[1]].Display)
	if hum and first then
		hum:EquipTool(first :: Tool)
	end
end

local function equipped(player: Player, weapon: string): Tool?
	local char = player.Character
	if not char then
		return nil
	end
	local tool = char:FindFirstChildOfClass("Tool")
	if tool and tool:GetAttribute("Weapon") == weapon then
		return tool
	end
	return nil
end

--------------------------------------------------------------------------------
-- Arena La Jaula
--------------------------------------------------------------------------------

local function arenaPlayers(): { Player }
	local list = {}
	for p in inArena do
		table.insert(list, p)
	end
	return list
end

local function arenaBroadcast(data)
	for p in inArena do
		arenaEvent:FireClient(p, data)
	end
end

local function spawnInArena(player: Player)
	local state = inArena[player]
	local char = player.Character
	if not state or not char then
		return
	end
	-- elegir el spawn más alejado de los demás jugadores
	local best, bestDist = arenaInfo.Spawns[1], -1
	for _, cf in arenaInfo.Spawns do
		local nearest = math.huge
		for other in inArena do
			local r = ActivityService.Root(other)
			if other ~= player and r then
				nearest = math.min(nearest, (r.Position - cf.Position).Magnitude)
			end
		end
		nearest += math.random() * 8
		if nearest > bestDist then
			best, bestDist = cf, nearest
		end
	end
	ActivityService.Teleport(player, best)
	local ff = Instance.new("ForceField")
	ff.Visible = true
	ff.Parent = char
	task.delay(Config.ArenaRespawnProtection, function()
		if ff.Parent then
			ff:Destroy()
		end
	end)
	giveWeapons(player, { state.Weapon, "Pistola" })
	arenaEvent:FireClient(player, { Kind = "Joined", Weapon = state.Weapon, Players = #arenaPlayers() })
end

local function leaveArena(player: Player)
	if not inArena[player] then
		return
	end
	inArena[player] = nil
	player:SetAttribute("InArena", nil)
	clearWeapons(player)
	arenaEvent:FireClient(player, { Kind = "Left" })
	local hum = ActivityService.Humanoid(player)
	if hum and hum.Health > 0 then
		hum.Health = hum.MaxHealth
		ActivityService.Teleport(player, arenaInfo.Outside)
	end
end

local function joinArena(player: Player, weapon: string)
	if inArena[player] then
		return
	end
	ActivityService.Leave(player)
	inArena[player] = { Weapon = weapon, Streak = 0 }
	player:SetAttribute("InArena", true)
	ActivityService.Set(player, "Arena", function()
		leaveArena(player)
	end)
	spawnInArena(player)
	arenaBroadcast({ Kind = "Feed", Text = player.DisplayName .. " entró a La Jaula" })
end

local function onArenaDeath(victim: Player, hum: Humanoid)
	local tagId = hum:GetAttribute("LastAttacker")
	local tagTime = hum:GetAttribute("LastAttackTime") or 0
	local killer = if tagId and os.clock() - tagTime < 8 then Players:GetPlayerByUserId(tagId) else nil
	local vp = DataService.Get(victim)
	if vp then
		vp.Shooting.Deaths += 1
	end
	local vs = inArena[victim]
	if vs then
		vs.Streak = 0
	end
	if killer and killer ~= victim and inArena[killer] then
		local ks = inArena[killer]
		ks.Streak += 1
		local kp = DataService.Get(killer)
		if kp then
			kp.Shooting.Kills += 1
		end
		local reward = Config.Rewards.ArenaKill
		if ks.Streak % 3 == 0 then
			reward += Config.Rewards.ArenaStreakBonus
			arenaBroadcast({ Kind = "Feed", Text = "🔥 " .. killer.DisplayName .. " lleva " .. ks.Streak .. " bajas seguidas", Hot = true })
		end
		DataService.AddCoins(killer, reward, "Baja en La Jaula")
		arenaBroadcast({ Kind = "Kill", Killer = killer.DisplayName, Victim = victim.DisplayName, Weapon = hum:GetAttribute("LastWeapon") })
	else
		arenaBroadcast({ Kind = "Kill", Killer = nil, Victim = victim.DisplayName })
	end
	DataService.Touch(victim)
end

--------------------------------------------------------------------------------
-- Galería de tiro (desafío de dianas)
--------------------------------------------------------------------------------

local function makeTarget(parent: Instance, pos: Vector3): Model
	local m = Instance.new("Model")
	m.Name = "Diana"
	local rings = {
		{ 4, Color3.fromRGB(240, 240, 240), "Outer" },
		{ 2.8, Color3.fromRGB(30, 30, 34), "Mid" },
		{ 1.6, Color3.fromRGB(220, 40, 50), "Inner" },
		{ 0.6, Color3.fromRGB(255, 210, 60), "Bull" },
	}
	local base: Part? = nil
	for i, r in rings do
		local p = Build.Part({
			Name = r[3],
			Shape = Enum.PartType.Cylinder,
			Size = Vector3.new(0.2 + i * 0.04, r[1], r[1]),
			CFrame = CFrame.new(pos) * CFrame.new(-i * 0.03, 0, 0),
			Color = r[2],
			Material = if r[3] == "Bull" then Enum.Material.Neon else Enum.Material.SmoothPlastic,
			Parent = m,
		})
		p:SetAttribute("Target", true)
		if i == 1 then
			base = p
		end
	end
	local post = Build.Part({ Name = "Post", Size = Vector3.new(0.3, pos.Y - 1, 0.3), Position = Vector3.new(pos.X + 0.2, (pos.Y + 1) / 2, pos.Z), Color = Color3.fromRGB(80, 60, 40), Material = Enum.Material.Wood, CanQuery = false, Parent = m })
	local _ = post
	m.PrimaryPart = base
	m.Parent = parent
	-- aparece "levantándose"
	m:PivotTo(m:GetPivot() * CFrame.new(0, -6, 0))
	local cv = Instance.new("CFrameValue")
	cv.Value = m:GetPivot()
	cv.Changed:Connect(function(v)
		if m.Parent then
			m:PivotTo(v)
		end
	end)
	TweenService:Create(cv, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Value = cv.Value * CFrame.new(0, 6, 0) }):Play()
	cv.Parent = m
	return m
end

local function endRange(player: Player, session)
	if session.Ended then
		return
	end
	session.Ended = true
	rangeSessions[player] = nil
	laneBusy[session.Lane.Index] = nil
	for _, t in session.Targets do
		t:Destroy()
	end
	clearWeapons(player)
	ActivityService.Clear(player, "Range")
	local score = session.Score
	local profile = DataService.Get(player)
	local best = false
	if profile and score > profile.Shooting.BestRange then
		profile.Shooting.BestRange = score
		best = true
	end
	local coins = math.floor(score / 100) * Config.Rewards.RangePer100Points
	if coins > 0 then
		DataService.AddCoins(player, coins, "Desafío de tiro")
	else
		DataService.Touch(player)
	end
	local rec = laneRecords[session.Lane.Index]
	if not rec or score > rec.Score then
		laneRecords[session.Lane.Index] = { Name = player.DisplayName, Score = score }
		rec = laneRecords[session.Lane.Index]
	end
	session.Lane.Board.Text = string.format("CARRIL %d\nRécord: %s (%d)", session.Lane.Index, rec.Name, rec.Score)
	rangeEvent:FireClient(player, { Kind = "End", Score = score, Hits = session.Hits, Shots = session.Shots, Best = best })
end

local function startRange(player: Player, lane)
	if laneBusy[lane.Index] then
		ActivityService.Notify(player, "Ese carril está ocupado.")
		return
	end
	ActivityService.Leave(player)
	local session = { Lane = lane, Score = 0, Hits = 0, Shots = 0, Targets = {}, Ended = false }
	laneBusy[lane.Index] = player
	rangeSessions[player] = session
	ActivityService.Set(player, "Range", function()
		endRange(player, session)
	end)
	ActivityService.Teleport(player, lane.Station)
	giveWeapons(player, { "Pistola", "Rifle" })
	rangeEvent:FireClient(player, { Kind = "Start", Time = Config.RangeChallengeTime })
	task.spawn(function()
		task.wait(3) -- cuenta atrás en el cliente
		local endsAt = os.clock() + Config.RangeChallengeTime
		while not session.Ended and os.clock() < endsAt do
			-- mantener 2-3 dianas activas
			local alive = 0
			for i = #session.Targets, 1, -1 do
				local t = session.Targets[i]
				if not t.Parent then
					table.remove(session.Targets, i)
				else
					alive += 1
				end
			end
			if alive < 3 then
				local x = math.random(math.floor(lane.MinX), math.floor(lane.MaxX))
				local pos = Vector3.new(x, math.random(30, 70) / 10, lane.Z + math.random(-25, 25) / 10)
				local t = makeTarget(workspace, pos)
				t:SetAttribute("Owner", player.UserId)
				t:SetAttribute("Distance", x - lane.Station.Position.X)
				table.insert(session.Targets, t)
				task.delay(math.random(26, 40) / 10, function()
					if t.Parent then
						t:Destroy()
					end
				end)
			end
			task.wait(0.45)
			local hrp = ActivityService.Root(player)
			if not hrp or (hrp.Position - lane.Station.Position).Magnitude > 20 then
				break
			end
		end
		if not session.Ended then
			endRange(player, session)
		end
	end)
end

local function scoreTarget(player: Player, part: BasePart, pos: Vector3)
	local session = rangeSessions[player]
	local model = part:FindFirstAncestorOfClass("Model")
	if not session or not model or model:GetAttribute("Owner") ~= player.UserId then
		return
	end
	local center = (model.PrimaryPart :: BasePart).Position
	local off = Vector3.new(0, pos.Y - center.Y, pos.Z - center.Z).Magnitude
	local pts = if off <= 0.35 then 100 elseif off <= 0.85 then 60 elseif off <= 1.45 then 35 else 15
	local dist = model:GetAttribute("Distance") or 40
	pts = math.floor(pts * (1 + dist / 120))
	session.Score += pts
	session.Hits += 1
	rangeEvent:FireClient(player, { Kind = "Hit", Points = pts, Score = session.Score, Bull = off <= 0.35, Position = pos })
	model:Destroy()
end

--------------------------------------------------------------------------------
-- Disparo
--------------------------------------------------------------------------------

local function onFire(player: Player, weapon, origin, directions)
	if typeof(weapon) ~= "string" or typeof(origin) ~= "Vector3" or typeof(directions) ~= "table" then
		return
	end
	local def = W[weapon]
	if not def then
		return
	end
	local tool = equipped(player, weapon)
	if not tool or tool:GetAttribute("Reloading") then
		return
	end
	local ammo = tool:GetAttribute("Ammo") or 0
	if ammo <= 0 then
		return
	end
	local now = os.clock()
	lastFire[player] = lastFire[player] or {}
	local last = lastFire[player][weapon] or 0
	if now - last < def.FireRate * 0.8 then
		return
	end
	lastFire[player][weapon] = now
	local char = player.Character
	local head = char and char:FindFirstChild("Head") :: BasePart?
	if not head or (head.Position - origin).Magnitude > 10 then
		return
	end
	if #directions > def.Pellets then
		return
	end
	tool:SetAttribute("Ammo", ammo - 1)
	local session = rangeSessions[player]
	if session then
		session.Shots += 1
	end

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { char }
	local hits = {}
	local damageBy: { [Humanoid]: number } = {}
	local headshot = false
	local aim: Vector3? = nil
	for _, dir in directions do
		if typeof(dir) ~= "Vector3" or dir.Magnitude < 0.5 then
			continue
		end
		dir = dir.Unit
		-- todas las balas deben ir más o menos en la misma dirección
		if aim and aim:Dot(dir) < math.cos(math.rad(def.Spread * 2 + 3)) then
			continue
		end
		aim = aim or dir
		local result = workspace:Raycast(origin, dir * def.Range, params)
		local endPos = origin + dir * def.Range
		if result then
			endPos = result.Position
			local hitPart = result.Instance
			if hitPart:GetAttribute("Target") then
				scoreTarget(player, hitPart :: BasePart, result.Position)
			else
				local model = hitPart:FindFirstAncestorOfClass("Model")
				local hum = model and model:FindFirstChildOfClass("Humanoid")
				local victim = model and Players:GetPlayerFromCharacter(model)
				if hum and victim and inArena[player] and inArena[victim] and hum.Health > 0 and not model:FindFirstChildOfClass("ForceField") then
					local dmg = def.Damage
					if hitPart.Name == "Head" then
						dmg *= def.HeadMult
						headshot = true
					end
					damageBy[hum] = (damageBy[hum] or 0) + dmg
				end
			end
		end
		table.insert(hits, endPos)
	end
	local kill = false
	for hum, dmg in damageBy do
		hum:SetAttribute("LastAttacker", player.UserId)
		hum:SetAttribute("LastAttackTime", os.clock())
		hum:SetAttribute("LastWeapon", def.Display)
		hum:TakeDamage(dmg)
		if hum.Health <= 0 then
			kill = true
		end
	end
	if next(damageBy) then
		fxEvent:FireClient(player, { Kind = "HitMarker", Head = headshot, Kill = kill })
	end
	for _, other in Players:GetPlayers() do
		if other ~= player then
			fxEvent:FireClient(other, { Kind = "Shot", Shooter = char, Weapon = weapon, Origin = origin, Hits = hits })
		end
	end
end

local function onReload(player: Player, weapon)
	if typeof(weapon) ~= "string" or not W[weapon] then
		return
	end
	local tool = equipped(player, weapon)
	if not tool or tool:GetAttribute("Reloading") then
		return
	end
	local def = W[weapon]
	if (tool:GetAttribute("Ammo") or 0) >= def.Mag then
		return
	end
	tool:SetAttribute("Reloading", true)
	task.delay(def.Reload, function()
		if tool.Parent then
			tool:SetAttribute("Ammo", def.Mag)
			tool:SetAttribute("Reloading", false)
		end
	end)
end

--------------------------------------------------------------------------------
-- Arranque
--------------------------------------------------------------------------------

function WeaponService.Start(rangeInfo)
	arenaInfo = rangeInfo.Arena
	for _, lane in rangeInfo.Lanes do
		lane.Board.Text = "CARRIL " .. lane.Index
		lane.Prompt.Triggered:Connect(function(player)
			startRange(player, lane)
		end)
	end
	arenaInfo.EnterPrompt.Triggered:Connect(function(player)
		if inArena[player] then
			return
		end
		Net.Event("ArenaLoadout"):FireClient(player)
	end)
	Net.Event("ArenaLoadout").OnServerEvent:Connect(function(player, weapon)
		if typeof(weapon) ~= "string" or not W[weapon] then
			return
		end
		local root = ActivityService.Root(player)
		if not root or (root.Position - arenaInfo.Outside.Position).Magnitude > 30 then
			return
		end
		joinArena(player, weapon)
	end)
	arenaInfo.ExitPrompt.Triggered:Connect(function(player)
		if inArena[player] then
			ActivityService.Leave(player)
		end
	end)
	Net.Event("WeaponFire").OnServerEvent:Connect(onFire)
	Net.Event("WeaponReload").OnServerEvent:Connect(onReload)

	local function hookCharacter(player: Player, char: Model)
		local hum = char:WaitForChild("Humanoid", 10) :: Humanoid?
		if not hum then
			return
		end
		hum.Died:Connect(function()
			if inArena[player] then
				onArenaDeath(player, hum)
			end
		end)
		if inArena[player] then
			task.wait(0.2)
			spawnInArena(player)
		end
	end
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(char)
			hookCharacter(player, char)
		end)
		if player.Character then
			task.spawn(hookCharacter, player, player.Character)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, p in Players:GetPlayers() do
		onPlayer(p)
	end
	Players.PlayerRemoving:Connect(function(p)
		lastFire[p] = nil
		inArena[p] = nil
	end)
end

return WeaponService
