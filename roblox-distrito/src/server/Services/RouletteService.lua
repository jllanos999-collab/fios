-- Ruleta de Plomo (El Sótano): duelo por turnos con una escopeta cargada con cartuchos
-- reales y de fogueo. Contra otro jugador o contra la casa ("El Tasador").

local Players = game:GetService("Players")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local DataService = require(script.Parent.DataService)
local ActivityService = require(script.Parent.ActivityService)

local R = Config.Roulette
local RouletteService = {}

local stateEvent = Net.Event("RouletteState")
local tables = {}
local seatedAt = {} -- [Player] = { Table, Side }

local ITEMS = { "Lupa", "Palanca", "Sierra", "Esposas", "Vendaje", "Sonar" }
local ITEM_INFO = {
	Lupa = "Mira en secreto el cartucho actual.",
	Palanca = "Expulsa el cartucho actual (todos lo ven).",
	Sierra = "El próximo disparo hace doble daño.",
	Esposas = "Tu rival pierde su próximo turno.",
	Vendaje = "Recupera 1 vida.",
	Sonar = "Revela si un cartucho futuro es real o fogueo.",
}
RouletteService.ItemInfo = ITEM_INFO

local function other(side: number): number
	return if side == 1 then 2 else 1
end

local function isBot(g, side: number): boolean
	return g.Players[side] == "BOT"
end

local function send(g, side: number, data)
	local p = g.Players[side]
	if typeof(p) == "Instance" and p.Parent then
		data.Table = g.Table.Info.Index
		stateEvent:FireClient(p, data)
	end
end

local function sendBoth(g, data)
	send(g, 1, table.clone(data))
	send(g, 2, table.clone(data))
end

local function counts(g)
	local live, blank = 0, 0
	for _, s in g.Shells do
		if s.Live then
			live += 1
		else
			blank += 1
		end
	end
	return live, blank
end

local function snapshot(g, side: number)
	local live, blank = counts(g)
	return {
		Kind = "State",
		MySide = side,
		Names = g.Names,
		Lives = g.Lives,
		MaxLives = g.MaxLives,
		Items = g.Items,
		Turn = g.Turn,
		Saw = g.Saw,
		Cuffed = g.Cuffed,
		RoundWins = g.RoundWins,
		Round = g.Round,
		ShellsLeft = live + blank,
		TimeLeft = math.max(0, math.floor(g.TurnEnds - os.clock())),
		Busy = g.Busy,
		ItemInfo = ITEM_INFO,
	}
end

local function pushState(g)
	send(g, 1, snapshot(g, 1))
	send(g, 2, snapshot(g, 2))
end

local function updateSign(t)
	local info = t.Info
	if t.Game then
		info.Sign.Text = string.format("MESA %d · %s vs %s", info.Index, t.Game.Names[1], t.Game.Names[2])
	else
		local n = (if t.Seats[1] then 1 else 0) + (if t.Seats[2] then 1 else 0)
		info.Sign.Text = if n == 0 then "MESA " .. info.Index .. " · LIBRE" else "MESA " .. info.Index .. " · " .. n .. "/2"
	end
end

local function lobby(t, side: number)
	local p = t.Seats[side]
	if not p then
		return
	end
	local opp = t.Seats[other(side)]
	stateEvent:FireClient(p, {
		Kind = "Lobby",
		Table = t.Info.Index,
		MySide = side,
		Camera = t.Info.Cameras[side],
		Opponent = if opp then opp.DisplayName else nil,
		Challenge = t.Challenge and t.Challenge.From ~= p and t.Challenge.Wager or nil,
		Pending = t.Challenge and t.Challenge.From == p and t.Challenge.Wager or nil,
		Wagers = R.Wagers,
		HouseEntry = Config.Rewards.RouletteBotEntry,
		HousePrize = Config.Rewards.RouletteBotWin,
	})
end

--------------------------------------------------------------------------------
-- Partida
--------------------------------------------------------------------------------

local nextTurn -- forward
local finishGame -- forward

local function loadShells(g)
	local n = math.random(2, 8)
	local live = math.clamp(math.random(math.max(1, math.floor(n / 3)), math.ceil(n / 2) + (if math.random() < 0.3 then 1 else 0)), 1, n - 1)
	local shells = {}
	for i = 1, n do
		g.ShellId += 1
		table.insert(shells, { Id = g.ShellId, Live = i <= live })
	end
	-- mezclar
	for i = #shells, 2, -1 do
		local j = math.random(1, i)
		shells[i], shells[j] = shells[j], shells[i]
	end
	g.Shells = shells
	g.Known = { {}, {} }
	-- orden visual (no es el real)
	local visual = {}
	for i = 1, live do
		table.insert(visual, true)
	end
	for i = 1, n - live do
		table.insert(visual, false)
	end
	for i = #visual, 2, -1 do
		local j = math.random(1, i)
		visual[i], visual[j] = visual[j], visual[i]
	end
	local dealt = { {}, {} }
	local count = R.ItemsPerLoad[math.min(g.Round, #R.ItemsPerLoad)]
	for side = 1, 2 do
		for _ = 1, count do
			if #g.Items[side] < R.MaxItems then
				local item = ITEMS[math.random(1, #ITEMS)]
				table.insert(g.Items[side], item)
				table.insert(dealt[side], item)
			end
		end
	end
	send(g, 1, { Kind = "Load", Live = live, Blank = n - live, Visual = visual, Dealt = dealt[1] })
	send(g, 2, { Kind = "Load", Live = live, Blank = n - live, Visual = visual, Dealt = dealt[2] })
end

local function startRound(g)
	g.Round += 1
	local lives = R.LivesPerRound[math.min(g.Round, #R.LivesPerRound)]
	g.Lives = { lives, lives }
	g.MaxLives = lives
	g.Items = { {}, {} }
	g.Saw = false
	g.Cuffed = { false, false }
	sendBoth(g, { Kind = "Round", Round = g.Round, Lives = lives })
	task.wait(2.2)
	if g.Ended then
		return
	end
	loadShells(g)
	g.Busy = true
	pushState(g)
	task.wait(3.2)
	if g.Ended then
		return
	end
	g.Busy = false
	g.Turn = if g.Round % 2 == 1 then 1 else 2
	nextTurn(g, false)
end

local function useItem(g, side: number, index: number): boolean
	local items = g.Items[side]
	local item = items[index]
	if not item or g.Busy or g.Turn ~= side or #g.Shells == 0 then
		return false
	end
	local cur = g.Shells[1]
	local opp = other(side)
	if item == "Sierra" and g.Saw then
		return false
	elseif item == "Esposas" and g.Cuffed[opp] then
		return false
	elseif item == "Vendaje" and g.Lives[side] >= g.MaxLives then
		return false
	end
	table.remove(items, index)
	local public = { Kind = "Item", Side = side, Item = item }
	if item == "Lupa" then
		g.Known[side][cur.Id] = cur.Live
		send(g, side, { Kind = "Peek", Live = cur.Live })
	elseif item == "Palanca" then
		table.remove(g.Shells, 1)
		public.Ejected = cur.Live
		g.Known[1][cur.Id] = nil
		g.Known[2][cur.Id] = nil
	elseif item == "Sierra" then
		g.Saw = true
	elseif item == "Esposas" then
		g.Cuffed[opp] = true
	elseif item == "Vendaje" then
		g.Lives[side] = math.min(g.MaxLives, g.Lives[side] + 1)
	elseif item == "Sonar" then
		local idx = if #g.Shells > 1 then math.random(2, #g.Shells) else 1
		local s = g.Shells[idx]
		g.Known[side][s.Id] = s.Live
		send(g, side, { Kind = "Sonar", Position = idx, Live = s.Live })
	end
	sendBoth(g, public)
	if item == "Palanca" and #g.Shells == 0 then
		g.Busy = true
		pushState(g)
		task.wait(1.5)
		if g.Ended then
			return true
		end
		loadShells(g)
		pushState(g)
		task.wait(3)
		g.Busy = false
	end
	pushState(g)
	return true
end

local function shoot(g, side: number, targetSelf: boolean)
	if g.Busy or g.Turn ~= side or #g.Shells == 0 or g.Ended then
		return
	end
	g.Busy = true
	g.TurnToken += 1
	local target = if targetSelf then side else other(side)
	local shell = table.remove(g.Shells, 1)
	local dmg = if g.Saw then 2 else 1
	g.Saw = false
	sendBoth(g, { Kind = "Aim", Shooter = side, Target = target })
	local seatsInfo = g.Table.Info.Seats
	local worldBase = {
		Kind = "World",
		Table = g.Table.Info.Index,
		Gun = g.Table.Info.Shotgun,
		Center = g.Table.Info.Center,
		From = seatsInfo[side].Position + Vector3.new(0, 2.6, 0),
		To = seatsInfo[target].Position + Vector3.new(0, 2.6, 0),
		TargetPlayer = if typeof(g.Players[target]) == "Instance" then g.Players[target] else nil,
	}
	local aimMsg = table.clone(worldBase)
	aimMsg.Phase = "Aim"
	stateEvent:FireAllClients(aimMsg)
	task.wait(1.6)
	if g.Ended then
		return
	end
	if shell.Live then
		g.Lives[target] = math.max(0, g.Lives[target] - dmg)
	end
	sendBoth(g, { Kind = "Shot", Shooter = side, Target = target, Live = shell.Live, Damage = if shell.Live then dmg else 0 })
	local fireMsg = table.clone(worldBase)
	fireMsg.Phase = "Fire"
	fireMsg.Live = shell.Live
	stateEvent:FireAllClients(fireMsg)
	task.wait(if shell.Live then 2.2 else 1.3)
	if g.Ended then
		return
	end
	if g.Lives[target] <= 0 then
		local winner = other(target)
		g.RoundWins[winner] += 1
		sendBoth(g, { Kind = "RoundEnd", Winner = winner, RoundWins = g.RoundWins })
		task.wait(2.5)
		if g.Ended then
			return
		end
		if g.RoundWins[winner] >= math.ceil(R.Rounds / 2) then
			finishGame(g, winner, "Victoria")
			return
		end
		g.Busy = false
		startRound(g)
		return
	end
	if #g.Shells == 0 then
		pushState(g)
		task.wait(1)
		loadShells(g)
		pushState(g)
		task.wait(3)
		if g.Ended then
			return
		end
	end
	g.Busy = false
	local keep = targetSelf and not shell.Live
	nextTurn(g, not keep)
end

local function botThink(g)
	local side = 2
	local token = g.TurnToken
	task.wait(1.4)
	while not g.Ended and g.Turn == side and g.TurnToken == token and not g.Busy do
		local cur = g.Shells[1]
		if not cur then
			return
		end
		local known = g.Known[side][cur.Id]
		local live, blank = counts(g)
		local p = live / math.max(1, live + blank)
		local items = g.Items[side]
		local function has(name)
			return table.find(items, name)
		end
		local acted = false
		local function try(name)
			local i = has(name)
			if i and useItem(g, side, i) then
				acted = true
			end
			return acted
		end
		if known == nil and has("Lupa") and try("Lupa") then
		elseif g.Lives[side] < g.MaxLives and has("Vendaje") and try("Vendaje") then
		elseif known == nil and #g.Shells > 1 and has("Sonar") and math.random() < 0.5 and try("Sonar") then
		elseif known == nil and p == 0.5 and has("Palanca") and try("Palanca") then
		elseif known == true or (known == nil and p > 0.5) then
			if not g.Cuffed[1] and has("Esposas") and try("Esposas") then
			elseif not g.Saw and has("Sierra") and try("Sierra") then
			else
				shoot(g, side, false)
				return
			end
		elseif known == false or (known == nil and p < 0.5) then
			shoot(g, side, true)
			return
		else
			shoot(g, side, false)
			return
		end
		if not acted then
			shoot(g, side, false)
			return
		end
		task.wait(1.2)
	end
end

nextTurn = function(g, pass: boolean)
	if g.Ended then
		return
	end
	if pass then
		local opp = other(g.Turn)
		if g.Cuffed[opp] then
			g.Cuffed[opp] = false
			sendBoth(g, { Kind = "Skip", Side = opp })
		else
			g.Turn = opp
		end
	end
	g.TurnToken += 1
	local token = g.TurnToken
	g.TurnEnds = os.clock() + R.TurnTime
	pushState(g)
	if isBot(g, g.Turn) then
		task.spawn(botThink, g)
	else
		task.delay(R.TurnTime, function()
			if not g.Ended and g.TurnToken == token and not g.Busy then
				-- tiempo agotado: dispara al rival automáticamente
				shoot(g, g.Turn, false)
			end
		end)
	end
end

local function standUp(t, side: number)
	local p = t.Seats[side]
	if not p then
		return
	end
	t.Seats[side] = nil
	seatedAt[p] = nil
	if t.Challenge and t.Challenge.From == p then
		t.Challenge = nil
	end
	stateEvent:FireClient(p, { Kind = "Closed", Table = t.Info.Index })
	local hum = ActivityService.Humanoid(p)
	if hum and hum.SeatPart == t.Info.Seats[side] then
		hum.Sit = false
		hum.Jump = true
	end
	updateSign(t)
	lobby(t, other(side))
end

finishGame = function(g, winner: number, reason: string)
	if g.Ended then
		return
	end
	g.Ended = true
	local t = g.Table
	local vsHouse = isBot(g, 1) or isBot(g, 2)
	for side = 1, 2 do
		local p: any = g.Players[side]
		if typeof(p) == "Instance" then
			local profile = DataService.Get(p)
			local won = side == winner
			if profile then
				if won then
					profile.Roulette.Wins += 1
				else
					profile.Roulette.Losses += 1
				end
			end
			if won then
				local prize = if vsHouse then Config.Rewards.RouletteBotWin else g.Wager * 2
				if prize > 0 then
					DataService.AddCoins(p, prize, "Ruleta de Plomo")
				else
					DataService.Touch(p)
				end
			else
				DataService.Touch(p)
			end
			send(g, side, { Kind = "GameEnd", Winner = winner, Reason = reason, Names = g.Names })
		end
	end
	if vsHouse then
		t.Info.Dealer:PivotTo(t.Info.DealerSpot - Vector3.new(0, 60, 0))
	end
	t.Game = nil
	updateSign(t)
	task.delay(4, function()
		if t.Game then
			return
		end
		for side = 1, 2 do
			if t.Seats[side] then
				lobby(t, side)
			end
		end
	end)
end

local function startGame(t, wager: number, vsHouse: boolean)
	local p1, p2 = t.Seats[1], t.Seats[2]
	local players = { p1 or "BOT", p2 or "BOT" }
	if vsHouse then
		-- el jugador humano siempre es el lado 1 para la casa
		local human = p1 or p2
		players = { human, "BOT" }
	end
	local g = {
		Table = t,
		Players = players,
		Names = {},
		Lives = { 0, 0 },
		MaxLives = 0,
		Items = { {}, {} },
		Shells = {},
		Known = { {}, {} },
		ShellId = 0,
		Turn = 1,
		TurnToken = 0,
		TurnEnds = 0,
		Saw = false,
		Cuffed = { false, false },
		RoundWins = { 0, 0 },
		Round = 0,
		Busy = true,
		Wager = wager,
		Ended = false,
	}
	for side = 1, 2 do
		local p: any = players[side]
		g.Names[side] = if typeof(p) == "Instance" then p.DisplayName else "El Tasador"
	end
	t.Game = g
	t.Challenge = nil
	if vsHouse then
		t.Info.Dealer:PivotTo(t.Info.DealerSpot)
		-- si el humano estaba en la silla 2, lo pasamos a la 1 (mirando al Tasador)
		local human = players[1]
		if t.Seats[2] == human then
			t.Seats[2] = nil
			t.Seats[1] = human
			seatedAt[human] = { Table = t, Side = 1 }
			local hum = ActivityService.Humanoid(human)
			if hum then
				t.Info.Seats[1]:Sit(hum)
			end
		end
	end
	updateSign(t)
	for side = 1, 2 do
		send(g, side, { Kind = "Start", MySide = side, Names = g.Names, Camera = t.Info.Cameras[side], VsHouse = vsHouse })
	end
	task.spawn(startRound, g)
end

local function sit(t, side: number, player: Player)
	if t.Seats[side] or seatedAt[player] then
		return
	end
	if t.Game then
		ActivityService.Notify(player, "Hay una partida en curso en esta mesa.")
		return
	end
	local hum = ActivityService.Humanoid(player)
	if not hum then
		return
	end
	ActivityService.Leave(player)
	t.Seats[side] = player
	seatedAt[player] = { Table = t, Side = side }
	t.Info.Seats[side]:Sit(hum)
	ActivityService.Set(player, "Roulette", function()
		local g = t.Game
		local at = seatedAt[player]
		if g and not g.Ended and at then
			local mySide = if g.Players[1] == player then 1 else 2
			finishGame(g, other(mySide), "Abandono")
		end
		if at then
			standUp(t, at.Side)
		end
	end)
	updateSign(t)
	lobby(t, side)
	lobby(t, other(side))
end

function RouletteService.Start(basementInfo)
	for _, info in basementInfo.Tables do
		local t = { Info = info, Seats = {}, Game = nil, Challenge = nil }
		table.insert(tables, t)
		for side = 1, 2 do
			info.Prompts[side].Triggered:Connect(function(player)
				sit(t, side, player)
			end)
			local seat = info.Seats[side]
			seat:GetPropertyChangedSignal("Occupant"):Connect(function()
				local p = t.Seats[side]
				if p then
					local hum = ActivityService.Humanoid(p)
					if seat.Occupant ~= hum then
						task.wait(0.3) -- el cambio de silla vs la casa reasienta
						local at = seatedAt[p]
						if at and at.Table == t and info.Seats[at.Side].Occupant ~= ActivityService.Humanoid(p) then
							ActivityService.Leave(p)
						end
					end
				end
			end)
		end
		updateSign(t)
	end

	Net.Event("RouletteAction").OnServerEvent:Connect(function(player, action, arg)
		local at = seatedAt[player]
		if not at or typeof(action) ~= "string" then
			return
		end
		local t = at.Table
		local g = t.Game
		if action == "Leave" then
			ActivityService.Leave(player)
			return
		end
		if g then
			local side = if g.Players[1] == player then 1 elseif g.Players[2] == player then 2 else nil
			if not side then
				return
			end
			if action == "Shoot" then
				shoot(g, side, arg == "Self")
			elseif action == "Item" and typeof(arg) == "number" then
				useItem(g, side, arg)
			end
			return
		end
		-- lobby
		local opp = t.Seats[other(at.Side)]
		if action == "VsHouse" then
			if opp then
				ActivityService.Notify(player, "Hay otro jugador en la mesa: ¡desafíalo!")
				return
			end
			if not DataService.AddCoins(player, -Config.Rewards.RouletteBotEntry, "Entrada: Ruleta de Plomo") then
				ActivityService.Notify(player, "Necesitas " .. Config.Rewards.RouletteBotEntry .. " " .. Config.Currency .. " para jugar contra la casa.", "Error")
				return
			end
			startGame(t, 0, true)
		elseif action == "Challenge" and typeof(arg) == "number" and table.find(R.Wagers, arg) then
			if not opp then
				return
			end
			if not DataService.CanAfford(player, arg) then
				ActivityService.Notify(player, "No tienes suficientes " .. Config.Currency .. ".", "Error")
				return
			end
			t.Challenge = { From = player, Wager = arg }
			lobby(t, 1)
			lobby(t, 2)
		elseif action == "Accept" then
			local ch = t.Challenge
			if not ch or ch.From == player or ch.From ~= opp then
				return
			end
			if not DataService.CanAfford(player, ch.Wager) or not DataService.CanAfford(opp, ch.Wager) then
				ActivityService.Notify(player, "Alguien no tiene suficientes " .. Config.Currency .. ".", "Error")
				t.Challenge = nil
				lobby(t, 1)
				lobby(t, 2)
				return
			end
			if ch.Wager > 0 then
				DataService.AddCoins(player, -ch.Wager, "Apuesta")
				DataService.AddCoins(opp, -ch.Wager, "Apuesta")
			end
			startGame(t, ch.Wager, false)
		end
	end)

	local _ = Players -- la salida del jugador la gestiona ActivityService (llama a Leave)
end

return RouletteService
