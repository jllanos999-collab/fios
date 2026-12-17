-- Magnate: juego de mesa de compra-venta de propiedades (2-4 jugadores, con bots opcionales).

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local BoardData = require(Shared.BoardData)
local Build = require(script.Parent.Parent.World.Build)
local DataService = require(script.Parent.DataService)
local ActivityService = require(script.Parent.ActivityService)

local M = Config.Magnate
local MagnateService = {}

local stateEvent = Net.Event("MagnateState")
local info -- LoungeInfo
local seats = {} -- [1..4] = Player | "BOT" | nil
local seatOf = {} -- [Player] = index
local game_ = nil
local hostSeat = nil

local TOKEN_COLORS = {
	Color3.fromRGB(230, 60, 70),
	Color3.fromRGB(60, 130, 240),
	Color3.fromRGB(250, 200, 50),
	Color3.fromRGB(70, 200, 110),
}
local BOT_NAMES = { "Bot Rosalía", "Bot Ernesto", "Bot Carmela", "Bot Tito" }

--------------------------------------------------------------------------------
-- Utilidades de estado
--------------------------------------------------------------------------------

local function seatName(i: number): string
	local s = seats[i]
	if s == "BOT" then
		return BOT_NAMES[i]
	elseif s then
		return s.DisplayName
	end
	return "—"
end

local function humans(): { Player }
	local list = {}
	for i = 1, M.MaxPlayers do
		local s = seats[i]
		if typeof(s) == "Instance" then
			table.insert(list, s :: any)
		end
	end
	return list
end

local function broadcast(data)
	for _, p in humans() do
		stateEvent:FireClient(p, data)
	end
end

local function log(g, text: string)
	table.insert(g.Log, text)
	if #g.Log > 40 then
		table.remove(g.Log, 1)
	end
	broadcast({ Kind = "Log", Text = text })
end

local function publicState()
	local g = game_
	local lobby = {}
	for i = 1, M.MaxPlayers do
		lobby[i] = { Name = seatName(i), Bot = seats[i] == "BOT", Taken = seats[i] ~= nil, Color = TOKEN_COLORS[i] }
	end
	if not g then
		return { Kind = "Lobby", Seats = lobby, Host = hostSeat }
	end
	local ps = {}
	for i, p in g.Players do
		ps[i] = {
			Seat = p.Seat,
			Name = p.Name,
			Money = p.Money,
			Pos = p.Pos,
			Jail = p.Jail,
			Bankrupt = p.Bankrupt,
			JailCards = p.JailCards,
			Color = TOKEN_COLORS[p.Seat],
			Bot = p.Bot,
		}
	end
	local owners = {}
	for idx, o in g.Owners do
		owners[tostring(idx)] = { Owner = o.Owner, Houses = o.Houses, Mortgaged = o.Mortgaged }
	end
	return {
		Kind = "Game",
		Seats = lobby,
		Players = ps,
		Owners = owners,
		Turn = g.Turn,
		Phase = g.Phase,
		Dice = g.Dice,
		Doubles = g.Doubles,
		Pending = g.Pending,
		TurnEnds = g.TurnEnds - os.clock(),
		Log = g.Log,
	}
end

local function push()
	local s = publicState()
	for _, p in humans() do
		local copy = table.clone(s)
		copy.MySeat = seatOf[p]
		copy.Camera = info.CameraCFrames[seatOf[p]]
		stateEvent:FireClient(p, copy)
	end
	if game_ then
		local cur = game_.Players[game_.Turn]
		info.InfoLabel.Text = string.format("MAGNATE\nTurno de %s\n%s", cur.Name, if game_.Dice then ("🎲 " .. game_.Dice[1] .. " + " .. game_.Dice[2]) else "")
	else
		local n = 0
		for i = 1, M.MaxPlayers do
			if seats[i] then
				n += 1
			end
		end
		info.InfoLabel.Text = string.format("MAGNATE\n%d/%d jugadores sentados\nSiéntate para jugar · añade bots si juegas solo", n, M.MaxPlayers)
	end
end

--------------------------------------------------------------------------------
-- Fichas y casas en el tablero
--------------------------------------------------------------------------------

local function tokenOffset(seat: number): Vector3
	local o = { Vector3.new(-0.5, 0, -0.5), Vector3.new(0.5, 0, -0.5), Vector3.new(-0.5, 0, 0.5), Vector3.new(0.5, 0, 0.5) }
	return o[seat]
end

local function makeToken(seat: number): Model
	local m = Instance.new("Model")
	m.Name = "Ficha" .. seat
	local base = Build.Part({ Name = "Base", Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.25, 0.9, 0.9), CFrame = CFrame.new(0, 0.12, 0) * CFrame.Angles(0, 0, math.rad(90)), Color = TOKEN_COLORS[seat], Material = Enum.Material.SmoothPlastic, CanCollide = false, Parent = m })
	Build.Part({ Name = "Body", Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.8, 0.45, 0.45), CFrame = CFrame.new(0, 0.6, 0) * CFrame.Angles(0, 0, math.rad(90)), Color = TOKEN_COLORS[seat], Material = Enum.Material.SmoothPlastic, CanCollide = false, Parent = m })
	local head = Build.Part({ Name = "Head", Shape = Enum.PartType.Ball, Size = Vector3.new(0.6, 0.6, 0.6), CFrame = CFrame.new(0, 1.15, 0), Color = TOKEN_COLORS[seat], Material = Enum.Material.Neon, CanCollide = false, Parent = m })
	head.CastShadow = false
	m.PrimaryPart = base
	m.Parent = info.Pieces
	return m
end

local function tokenCF(index: number, seat: number): CFrame
	return CFrame.new(info.SpacePositions[index] + tokenOffset(seat) + Vector3.new(0, 0.05, 0))
end

local function animateToken(p, path: { number })
	local m = p.Token
	if not m then
		return
	end
	for _, idx in path do
		local target = tokenCF(idx, p.Seat)
		local start = m:GetPivot()
		local cv = Instance.new("CFrameValue")
		cv.Value = start
		local conn = cv.Changed:Connect(function(v)
			m:PivotTo(v)
		end)
		local mid = start:Lerp(target, 0.5) + Vector3.new(0, 0.9, 0)
		local t1 = TweenService:Create(cv, TweenInfo.new(0.08, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Value = mid })
		t1:Play()
		t1.Completed:Wait()
		local t2 = TweenService:Create(cv, TweenInfo.new(0.08, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Value = target })
		t2:Play()
		t2.Completed:Wait()
		conn:Disconnect()
		cv:Destroy()
		m:PivotTo(target)
	end
end

local function renderOwnership(g, index: number)
	local part = info.SpaceParts[index]
	for _, c in part:GetChildren() do
		if c:IsA("BasePart") then
			c:Destroy()
		end
	end
	local o = g and g.Owners[index]
	if not o then
		return
	end
	local owner = g.Players[o.Owner]
	local rot = info.SpaceRotations[index]
	local base = CFrame.new(info.SpacePositions[index]) * rot
	local strip = Build.Part({ Name = "OwnerStrip", Size = Vector3.new(3.1, 0.06, 0.25), CFrame = base * CFrame.new(0, 0.1, 1.45), Color = TOKEN_COLORS[owner.Seat], Material = Enum.Material.Neon, CanCollide = false, CanQuery = false, Parent = part })
	strip.Transparency = if o.Mortgaged then 0.7 else 0
	strip.CastShadow = false
	if o.Houses >= 5 then
		Build.Part({ Name = "Hotel", Size = Vector3.new(1.4, 0.7, 0.6), CFrame = base * CFrame.new(0, 0.45, -1.1), Color = Color3.fromRGB(220, 40, 50), Material = Enum.Material.SmoothPlastic, CanCollide = false, Parent = part })
	else
		for h = 1, o.Houses do
			Build.Part({ Name = "Casa", Size = Vector3.new(0.5, 0.45, 0.5), CFrame = base * CFrame.new(-1.05 + (h - 1) * 0.7, 0.32, -1.1), Color = Color3.fromRGB(60, 190, 90), Material = Enum.Material.SmoothPlastic, CanCollide = false, Parent = part })
		end
	end
end

local function clearBoard()
	for _, c in info.Pieces:GetChildren() do
		c:Destroy()
	end
	for i = 0, BoardData.Count - 1 do
		renderOwnership(nil, i)
	end
end

--------------------------------------------------------------------------------
-- Reglas
--------------------------------------------------------------------------------

local function groupIndices(group: string): { number }
	local list = {}
	for i = 0, BoardData.Count - 1 do
		if BoardData.Spaces[i].Group == group then
			table.insert(list, i)
		end
	end
	return list
end

local function ownsGroup(g, pi: number, group: string): boolean
	for _, idx in groupIndices(group) do
		local o = g.Owners[idx]
		if not o or o.Owner ~= pi or o.Mortgaged then
			return false
		end
	end
	return true
end

local function rentFor(g, index: number, diceTotal: number): number
	local space = BoardData.Spaces[index]
	local o = g.Owners[index]
	if not o or o.Mortgaged then
		return 0
	end
	if space.Kind == "Property" then
		local rent = (space.Rent :: { number })[o.Houses + 1]
		if o.Houses == 0 and ownsGroup(g, o.Owner, space.Group :: string) then
			rent *= 2
		end
		return rent
	elseif space.Kind == "Station" then
		local n = 0
		for _, s in BoardData.Stations do
			local so = g.Owners[s]
			if so and so.Owner == o.Owner and not so.Mortgaged then
				n += 1
			end
		end
		return BoardData.StationRent(math.max(1, n))
	elseif space.Kind == "Utility" then
		return diceTotal * 8
	end
	return 0
end

local function netWorth(g, pi: number): number
	local p = g.Players[pi]
	local total = p.Money
	for idx, o in g.Owners do
		if o.Owner == pi then
			local s = BoardData.Spaces[idx]
			total += if o.Mortgaged then 0 else math.floor((s.Price or 0) / 2)
			total += o.Houses * math.floor((s.HouseCost or 0) / 2)
		end
	end
	return total
end

-- Intenta reunir dinero vendiendo casas e hipotecando (automático).
local function raiseFunds(g, pi: number, needed: number)
	local p = g.Players[pi]
	if p.Money >= needed then
		return
	end
	-- vender casas (de la más cara a la más barata)
	local owned = {}
	for idx, o in g.Owners do
		if o.Owner == pi then
			table.insert(owned, idx)
		end
	end
	table.sort(owned, function(a, b)
		return (BoardData.Spaces[a].Price or 0) > (BoardData.Spaces[b].Price or 0)
	end)
	for _, idx in owned do
		local o = g.Owners[idx]
		while o.Houses > 0 and p.Money < needed do
			o.Houses -= 1
			p.Money += math.floor((BoardData.Spaces[idx].HouseCost or 0) / 2)
			renderOwnership(g, idx)
		end
	end
	for _, idx in owned do
		local o = g.Owners[idx]
		if p.Money >= needed then
			break
		end
		if not o.Mortgaged and o.Houses == 0 then
			o.Mortgaged = true
			p.Money += math.floor((BoardData.Spaces[idx].Price or 0) / 2)
			renderOwnership(g, idx)
			log(g, p.Name .. " hipoteca " .. BoardData.Spaces[idx].Name)
		end
	end
end

local checkWinner -- forward

local function bankrupt(g, pi: number, creditor: number?)
	local p = g.Players[pi]
	p.Bankrupt = true
	log(g, "💀 " .. p.Name .. " está en bancarrota")
	for idx, o in g.Owners do
		if o.Owner == pi then
			if creditor then
				o.Owner = creditor
				o.Houses = 0
			else
				g.Owners[idx] = nil
			end
			renderOwnership(g, idx)
		end
	end
	if creditor then
		g.Players[creditor].Money += math.max(0, p.Money)
	end
	p.Money = 0
	if p.Token then
		p.Token:Destroy()
		p.Token = nil
	end
	checkWinner(g)
end

-- Paga una cantidad (a otro jugador o al banco). Devuelve false si quedó en bancarrota.
local function pay(g, pi: number, amount: number, to: number?): boolean
	local p = g.Players[pi]
	if amount <= 0 then
		return true
	end
	raiseFunds(g, pi, amount)
	if p.Money < amount then
		bankrupt(g, pi, to)
		return false
	end
	p.Money -= amount
	if to then
		g.Players[to].Money += amount
	end
	return true
end

local function alive(g): { number }
	local list = {}
	for i, p in g.Players do
		if not p.Bankrupt then
			table.insert(list, i)
		end
	end
	return list
end

checkWinner = function(g)
	local a = alive(g)
	if #a <= 1 and not g.Ended then
		g.Ended = true
		local winner = g.Players[a[1]]
		g.Phase = "End"
		if winner then
			log(g, "🏆 ¡" .. winner.Name .. " es el MAGNATE del distrito!")
			broadcast({ Kind = "End", Winner = winner.Name })
			if winner.Player then
				local profile = DataService.Get(winner.Player)
				if profile then
					profile.Magnate.Wins += 1
				end
				DataService.AddCoins(winner.Player, Config.Rewards.MagnateWin, "¡Ganaste Magnate!")
				ActivityService.NotifyAll("🎩 " .. winner.Name .. " ganó una partida de Magnate en el Salón Sereno", "Event")
			end
		end
		push()
		task.delay(6, function()
			if game_ == g then
				game_ = nil
				clearBoard()
				push()
			end
		end)
	end
end

local advanceTurn -- forward
local landOn -- forward

local function moveTo(g, pi: number, target: number, passStart: boolean)
	local p = g.Players[pi]
	local path = {}
	local pos = p.Pos
	while pos ~= target do
		pos = (pos + 1) % BoardData.Count
		table.insert(path, pos)
		if pos == 0 and passStart then
			p.Money += M.SalaryOnStart
			log(g, p.Name .. " pasa por la Salida y cobra $" .. M.SalaryOnStart)
		end
	end
	p.Pos = target
	animateToken(p, path)
end

local function sendToJail(g, pi: number)
	local p = g.Players[pi]
	p.Pos = BoardData.JailIndex
	p.Jail = 1
	g.Doubles = 0
	if p.Token then
		p.Token:PivotTo(tokenCF(BoardData.JailIndex, p.Seat))
	end
	log(g, "🚔 " .. p.Name .. " va a la cárcel")
end

local function drawCard(g, pi: number, diceTotal: number)
	local p = g.Players[pi]
	local card = BoardData.Cards[math.random(1, #BoardData.Cards)]
	log(g, "❓ " .. p.Name .. ": " .. card.Text)
	broadcast({ Kind = "Card", Name = p.Name, Text = card.Text })
	task.wait(1.6)
	if card.Kind == "Money" then
		if (card.Amount :: number) >= 0 then
			p.Money += card.Amount :: number
		else
			pay(g, pi, -(card.Amount :: number), nil)
		end
	elseif card.Kind == "MoveTo" then
		moveTo(g, pi, card.Target :: number, true)
		landOn(g, pi, diceTotal)
	elseif card.Kind == "MoveBy" then
		local target = (p.Pos + (card.Amount :: number)) % BoardData.Count
		p.Pos = target
		if p.Token then
			p.Token:PivotTo(tokenCF(target, p.Seat))
		end
		landOn(g, pi, diceTotal)
	elseif card.Kind == "Jail" then
		sendToJail(g, pi)
	elseif card.Kind == "JailFree" then
		p.JailCards += 1
	elseif card.Kind == "Repairs" then
		local total = 0
		for _, o in g.Owners do
			if o.Owner == pi then
				total += if o.Houses >= 5 then (card.Hotel :: number) else o.Houses * (card.House :: number)
			end
		end
		pay(g, pi, total, nil)
	elseif card.Kind == "Collect" then
		for _, oi in alive(g) do
			if oi ~= pi then
				pay(g, oi, card.Amount :: number, pi)
			end
		end
	elseif card.Kind == "PayEach" then
		for _, oi in alive(g) do
			if oi ~= pi and not p.Bankrupt then
				pay(g, pi, card.Amount :: number, oi)
			end
		end
	elseif card.Kind == "NearestStation" then
		local target = BoardData.Stations[1]
		for _, s in BoardData.Stations do
			if s > p.Pos then
				target = s
				break
			end
		end
		moveTo(g, pi, target, true)
		landOn(g, pi, diceTotal)
	end
end

landOn = function(g, pi: number, diceTotal: number)
	local p = g.Players[pi]
	if p.Bankrupt then
		return
	end
	local space = BoardData.Spaces[p.Pos]
	if space.Kind == "Property" or space.Kind == "Station" or space.Kind == "Utility" then
		local o = g.Owners[p.Pos]
		if not o then
			if p.Money >= (space.Price or 0) then
				g.Pending = { Kind = "Buy", Index = p.Pos, Price = space.Price, Name = space.Name }
			else
				log(g, p.Name .. " no puede pagar " .. space.Name)
			end
		elseif o.Owner ~= pi then
			local rent = rentFor(g, p.Pos, diceTotal)
			if rent > 0 then
				local owner = g.Players[o.Owner]
				log(g, string.format("%s paga $%d de renta a %s", p.Name, rent, owner.Name))
				pay(g, pi, rent, o.Owner)
			end
		end
	elseif space.Kind == "Tax" then
		log(g, p.Name .. " paga $" .. (space.Amount or 0) .. " (" .. space.Name .. ")")
		pay(g, pi, space.Amount or 0, nil)
	elseif space.Kind == "Chance" then
		drawCard(g, pi, diceTotal)
	elseif space.Kind == "GoToJail" then
		sendToJail(g, pi)
	end
end

local function buildable(g, pi: number): { number }
	local list = {}
	for idx, o in g.Owners do
		local s = BoardData.Spaces[idx]
		if o.Owner == pi and s.Kind == "Property" and o.Houses < 5 and ownsGroup(g, pi, s.Group :: string) then
			-- construcción pareja: no más de 1 casa de diferencia dentro del grupo
			local minH = 99
			for _, gi in groupIndices(s.Group :: string) do
				minH = math.min(minH, g.Owners[gi].Houses)
			end
			if o.Houses <= minH then
				table.insert(list, idx)
			end
		end
	end
	return list
end

local function build(g, pi: number, idx: number): boolean
	local p = g.Players[pi]
	if not table.find(buildable(g, pi), idx) then
		return false
	end
	local cost = BoardData.Spaces[idx].HouseCost or 0
	if p.Money < cost then
		return false
	end
	p.Money -= cost
	local o = g.Owners[idx]
	o.Houses += 1
	renderOwnership(g, idx)
	log(g, string.format("🏠 %s construye en %s (%s)", p.Name, BoardData.Spaces[idx].Name, if o.Houses >= 5 then "hotel" else o.Houses .. " casas"))
	return true
end

local function unmortgage(g, pi: number, idx: number): boolean
	local o = g.Owners[idx]
	local p = g.Players[pi]
	if not o or o.Owner ~= pi or not o.Mortgaged then
		return false
	end
	local cost = math.floor((BoardData.Spaces[idx].Price or 0) * 0.55)
	if p.Money < cost then
		return false
	end
	p.Money -= cost
	o.Mortgaged = false
	renderOwnership(g, idx)
	log(g, p.Name .. " levanta la hipoteca de " .. BoardData.Spaces[idx].Name)
	return true
end

--------------------------------------------------------------------------------
-- Turnos
--------------------------------------------------------------------------------

local function roll(g)
	local pi = g.Turn
	local p = g.Players[pi]
	if g.Phase ~= "Roll" then
		return
	end
	g.Phase = "Moving"
	local d1, d2 = math.random(1, 6), math.random(1, 6)
	g.Dice = { d1, d2 }
	local isDouble = d1 == d2
	broadcast({ Kind = "Dice", Dice = g.Dice, Name = p.Name })
	push()
	task.wait(1.2)
	if g.Ended then
		return
	end
	if p.Jail > 0 then
		if isDouble then
			log(g, p.Name .. " saca dobles y sale de la cárcel")
			p.Jail = 0
			isDouble = false -- no repite turno al salir
		else
			p.Jail += 1
			if p.Jail > 3 then
				log(g, p.Name .. " paga $" .. M.JailFine .. " tras 3 intentos")
				if not pay(g, pi, M.JailFine, nil) then
					advanceTurn(g)
					return
				end
				p.Jail = 0
			else
				log(g, p.Name .. " sigue en la cárcel")
				g.Phase = "Manage"
				g.Pending = nil
				push()
				return
			end
		end
	elseif isDouble then
		g.Doubles += 1
		if g.Doubles >= 3 then
			log(g, p.Name .. " saca 3 dobles seguidos...")
			sendToJail(g, pi)
			g.Phase = "Manage"
			push()
			return
		end
	end
	local target = (p.Pos + d1 + d2) % BoardData.Count
	moveTo(g, pi, target, true)
	log(g, string.format("🎲 %s saca %d y cae en %s", p.Name, d1 + d2, BoardData.Spaces[target].Name))
	landOn(g, pi, d1 + d2)
	if g.Ended or p.Bankrupt then
		if not g.Ended then
			advanceTurn(g)
		end
		return
	end
	g.Phase = if g.Pending then "Buy" else "Manage"
	g.RollAgain = isDouble and p.Jail == 0
	push()
end

local function decideBuy(g, accept: boolean)
	local pi = g.Turn
	local p = g.Players[pi]
	local pend = g.Pending
	if g.Phase ~= "Buy" or not pend then
		return
	end
	if accept and p.Money >= pend.Price then
		p.Money -= pend.Price
		g.Owners[pend.Index] = { Owner = pi, Houses = 0, Mortgaged = false }
		renderOwnership(g, pend.Index)
		log(g, string.format("✅ %s compra %s por $%d", p.Name, pend.Name, pend.Price))
	else
		log(g, p.Name .. " no compra " .. pend.Name)
	end
	g.Pending = nil
	g.Phase = "Manage"
	push()
end

local botTurn -- forward

local function startTurn(g)
	if g.Ended then
		return
	end
	local p = g.Players[g.Turn]
	g.Phase = "Roll"
	g.Pending = nil
	g.Dice = nil
	g.TurnToken += 1
	local token = g.TurnToken
	g.TurnEnds = os.clock() + M.TurnTime
	if p.Jail > 0 and p.JailCards > 0 then
		p.JailCards -= 1
		p.Jail = 0
		log(g, p.Name .. " usa su pase de abogado y sale de la cárcel")
	end
	push()
	if p.Bot then
		task.spawn(botTurn, g, token)
	else
		-- temporizador: si el jugador no actúa, el juego avanza por él
		task.spawn(function()
			while not g.Ended and g.TurnToken == token do
				task.wait(0.5)
				if os.clock() >= g.TurnEnds and g.TurnToken == token then
					if g.Phase == "Roll" then
						roll(g)
						g.TurnEnds = os.clock() + 12
					elseif g.Phase == "Buy" then
						decideBuy(g, false)
						g.TurnEnds = os.clock() + 6
					elseif g.Phase == "Manage" then
						advanceTurn(g)
						return
					end
				end
			end
		end)
	end
end

advanceTurn = function(g)
	if g.Ended then
		return
	end
	local p = g.Players[g.Turn]
	if g.RollAgain and not p.Bankrupt and g.Phase == "Manage" then
		g.RollAgain = false
		log(g, p.Name .. " sacó dobles: ¡tira otra vez!")
		g.TurnToken += 1
		startTurn(g)
		return
	end
	g.RollAgain = false
	g.Doubles = 0
	local n = #g.Players
	for _ = 1, n do
		g.Turn = g.Turn % n + 1
		if not g.Players[g.Turn].Bankrupt then
			break
		end
	end
	startTurn(g)
end

botTurn = function(g, token: number)
	local function wait(t)
		task.wait(t)
		return not g.Ended and g.TurnToken == token
	end
	if not wait(1.2) then
		return
	end
	roll(g)
	if g.Ended or g.TurnToken ~= token then
		return
	end
	if not wait(1) then
		return
	end
	local pi = g.Turn
	local p = g.Players[pi]
	if g.Phase == "Buy" and g.Pending then
		-- compra si le queda un colchón razonable
		decideBuy(g, p.Money - g.Pending.Price >= 120 or math.random() < 0.25)
		if not wait(0.8) then
			return
		end
	end
	-- construir si sobra dinero
	for _ = 1, 3 do
		local list = buildable(g, pi)
		local built = false
		for _, idx in list do
			local cost = BoardData.Spaces[idx].HouseCost or 0
			if p.Money - cost > 250 then
				built = build(g, pi, idx)
				if built then
					break
				end
			end
		end
		if not built then
			break
		end
		push()
		if not wait(0.6) then
			return
		end
	end
	if g.Phase == "Manage" and g.TurnToken == token then
		advanceTurn(g)
	end
end

local function startGame()
	if game_ then
		return
	end
	local list = {}
	for i = 1, M.MaxPlayers do
		local s = seats[i]
		if s then
			table.insert(list, {
				Seat = i,
				Player = if s == "BOT" then nil else s,
				Bot = s == "BOT",
				Name = seatName(i),
				Money = M.StartMoney,
				Pos = 0,
				Jail = 0,
				JailCards = 0,
				Bankrupt = false,
			})
		end
	end
	if #list < 2 then
		return
	end
	clearBoard()
	local g = {
		Players = list,
		Owners = {},
		Turn = math.random(1, #list),
		Phase = "Roll",
		Dice = nil,
		Doubles = 0,
		Pending = nil,
		TurnEnds = 0,
		TurnToken = 0,
		Log = {},
		Ended = false,
		RollAgain = false,
	}
	game_ = g
	for _, p in list do
		p.Token = makeToken(p.Seat)
		p.Token:PivotTo(tokenCF(0, p.Seat))
		if p.Player then
			local profile = DataService.Get(p.Player)
			if profile then
				profile.Magnate.Played += 1
			end
			DataService.AddCoins(p.Player, Config.Rewards.MagnatePlay, "Partida de Magnate")
		end
	end
	log(g, "🎩 ¡Comienza la partida! Empieza " .. list[g.Turn].Name)
	startTurn(g)
end

--------------------------------------------------------------------------------
-- Asientos
--------------------------------------------------------------------------------

local function leaveSeat(player: Player)
	local i = seatOf[player]
	if not i then
		return
	end
	seatOf[player] = nil
	seats[i] = nil
	stateEvent:FireClient(player, { Kind = "Closed" })
	local hum = ActivityService.Humanoid(player)
	if hum and hum.SeatPart == info.Seats[i] then
		hum.Sit = false
		hum.Jump = true
	end
	local g = game_
	if g then
		for pi, p in g.Players do
			if p.Player == player and not p.Bankrupt then
				log(g, p.Name .. " abandonó la mesa")
				p.Player = nil
				bankrupt(g, pi, nil)
				if g.Turn == pi and not g.Ended then
					advanceTurn(g)
				end
			end
		end
		-- si no quedan humanos, termina la partida
		if #humans() == 0 and game_ == g then
			g.Ended = true
			game_ = nil
			clearBoard()
		end
	end
	if hostSeat == i then
		hostSeat = nil
		for j = 1, M.MaxPlayers do
			if typeof(seats[j]) == "Instance" then
				hostSeat = j
				break
			end
		end
	end
	if not game_ then
		for j = 1, M.MaxPlayers do
			if seats[j] == "BOT" and not hostSeat then
				seats[j] = nil
			end
		end
	end
	push()
end

local function sit(player: Player, i: number)
	if seats[i] or seatOf[player] then
		return
	end
	if game_ then
		ActivityService.Notify(player, "Hay una partida en curso. ¡Espera a la siguiente!")
		return
	end
	local hum = ActivityService.Humanoid(player)
	if not hum then
		return
	end
	ActivityService.Leave(player)
	seats[i] = player
	seatOf[player] = i
	if not hostSeat then
		hostSeat = i
	end
	info.Seats[i]:Sit(hum)
	ActivityService.Set(player, "Magnate", function()
		leaveSeat(player)
	end)
	push()
end

function MagnateService.Start(loungeInfo)
	info = loungeInfo
	for i, prompt in info.SeatPrompts do
		prompt.Triggered:Connect(function(player)
			sit(player, i)
		end)
		local seat = info.Seats[i]
		seat:GetPropertyChangedSignal("Occupant"):Connect(function()
			local p: any = seats[i]
			if typeof(p) == "Instance" then
				task.wait(0.3)
				if seats[i] == p and seat.Occupant ~= ActivityService.Humanoid(p) then
					ActivityService.Leave(p)
				end
			end
		end)
	end

	Net.Event("MagnateAction").OnServerEvent:Connect(function(player, action, arg)
		local mySeat = seatOf[player]
		if not mySeat or typeof(action) ~= "string" then
			return
		end
		if action == "Leave" then
			ActivityService.Leave(player)
			return
		end
		local g = game_
		if not g then
			-- lobby: solo el anfitrión gestiona bots y arranca
			if mySeat ~= hostSeat then
				return
			end
			if action == "AddBot" then
				for i = 1, M.MaxPlayers do
					if not seats[i] then
						seats[i] = "BOT"
						break
					end
				end
			elseif action == "RemoveBot" then
				for i = M.MaxPlayers, 1, -1 do
					if seats[i] == "BOT" then
						seats[i] = nil
						break
					end
				end
			elseif action == "Start" then
				startGame()
				return
			end
			push()
			return
		end
		local cur = g.Players[g.Turn]
		if cur.Player ~= player then
			return
		end
		if action == "Roll" then
			roll(g)
		elseif action == "Buy" then
			decideBuy(g, true)
		elseif action == "Pass" then
			decideBuy(g, false)
		elseif action == "Build" and typeof(arg) == "number" then
			if g.Phase == "Manage" or g.Phase == "Roll" then
				if build(g, g.Turn, arg) then
					push()
				end
			end
		elseif action == "Unmortgage" and typeof(arg) == "number" then
			if unmortgage(g, g.Turn, arg) then
				push()
			end
		elseif action == "PayJail" then
			if g.Phase == "Roll" and cur.Jail > 0 and cur.Money >= M.JailFine then
				cur.Money -= M.JailFine
				cur.Jail = 0
				log(g, cur.Name .. " paga la fianza")
				push()
			end
		elseif action == "EndTurn" then
			if g.Phase == "Manage" then
				advanceTurn(g)
			end
		end
	end)
	push()
	local _ = Players
	local _ = netWorth
end

return MagnateService
