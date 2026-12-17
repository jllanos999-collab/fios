--!strict
-- Guardado de progreso con DataStore (reintentos, autoguardado y cierre seguro).

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)

local DataService = {}

export type Painting = { Title: string, Artist: string, Data: string }

export type Profile = {
	Coins: number,
	BoxStyle: string,
	Boxing: { Wins: number, Losses: number, KOs: number },
	Shooting: { Kills: number, Deaths: number, BestRange: number },
	Art: { Sold: number, Earned: number, Tips: number },
	Roulette: { Wins: number, Losses: number },
	Magnate: { Wins: number, Played: number },
	SecretFound: boolean,
	Portfolio: { { Title: string, Price: number, Data: string } },
	Collection: { Painting },
}

local function defaultProfile(): Profile
	return {
		Coins = Config.StartingCoins,
		BoxStyle = "Fajador",
		Boxing = { Wins = 0, Losses = 0, KOs = 0 },
		Shooting = { Kills = 0, Deaths = 0, BestRange = 0 },
		Art = { Sold = 0, Earned = 0, Tips = 0 },
		Roulette = { Wins = 0, Losses = 0 },
		Magnate = { Wins = 0, Played = 0 },
		SecretFound = false,
		Portfolio = {},
		Collection = {},
	}
end

-- Rellena campos nuevos en perfiles antiguos.
local function reconcile(data: any, template: any): any
	if typeof(data) ~= "table" then
		return template
	end
	for k, v in template do
		if data[k] == nil then
			data[k] = v
		elseif typeof(v) == "table" and typeof(data[k]) == "table" and next(v) ~= nil and #v == 0 then
			reconcile(data[k], v)
		end
	end
	return data
end

local storeOk, store = pcall(function()
	return DataStoreService:GetDataStore("DistritoNeon_v1")
end)

local profiles: { [Player]: Profile } = {}
local loaded: { [Player]: boolean } = {}
local changedCallbacks: { (Player, Profile) -> () } = {}

local function key(player: Player): string
	return "u_" .. player.UserId
end

local function retry<T>(fn: () -> T, attempts: number): (boolean, T?)
	for i = 1, attempts do
		local ok, result = pcall(fn)
		if ok then
			return true, result
		end
		warn("[DataService] intento " .. i .. " falló: " .. tostring(result))
		task.wait(1.5 * i)
	end
	return false, nil
end

local function makeLeaderstats(player: Player, profile: Profile)
	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	local coins = Instance.new("IntValue")
	coins.Name = Config.Currency
	coins.Value = profile.Coins
	coins.Parent = ls
	local wins = Instance.new("IntValue")
	wins.Name = "Victorias"
	wins.Value = profile.Boxing.Wins + profile.Roulette.Wins + profile.Magnate.Wins
	wins.Parent = ls
	ls.Parent = player
end

local function refreshLeaderstats(player: Player, profile: Profile)
	local ls = player:FindFirstChild("leaderstats")
	if not ls then
		return
	end
	local coins = ls:FindFirstChild(Config.Currency) :: IntValue?
	if coins then
		coins.Value = profile.Coins
	end
	local wins = ls:FindFirstChild("Victorias") :: IntValue?
	if wins then
		wins.Value = profile.Boxing.Wins + profile.Roulette.Wins + profile.Magnate.Wins
	end
end

function DataService.Get(player: Player): Profile?
	return profiles[player]
end

function DataService.WaitFor(player: Player): Profile?
	local t = 0
	while not loaded[player] and player.Parent and t < 30 do
		t += task.wait(0.1)
	end
	return profiles[player]
end

function DataService.OnChanged(cb: (Player, Profile) -> ())
	table.insert(changedCallbacks, cb)
end

-- Notifica al cliente y actualiza leaderstats tras cualquier cambio.
function DataService.Touch(player: Player)
	local profile = profiles[player]
	if not profile then
		return
	end
	refreshLeaderstats(player, profile)
	Net.Event("DataSync"):FireClient(player, {
		Coins = profile.Coins,
		BoxStyle = profile.BoxStyle,
		Boxing = profile.Boxing,
		Shooting = profile.Shooting,
		Art = profile.Art,
		Roulette = profile.Roulette,
		Magnate = profile.Magnate,
		SecretFound = profile.SecretFound,
	})
	for _, cb in changedCallbacks do
		task.spawn(cb, player, profile)
	end
end

function DataService.AddCoins(player: Player, amount: number, reason: string?): boolean
	local profile = profiles[player]
	if not profile then
		return false
	end
	amount = math.floor(amount)
	if amount < 0 and profile.Coins + amount < 0 then
		return false
	end
	profile.Coins += amount
	DataService.Touch(player)
	if amount ~= 0 then
		Net.Event("Notify"):FireClient(player, {
			Kind = "Coins",
			Amount = amount,
			Text = reason,
		})
	end
	return true
end

function DataService.CanAfford(player: Player, amount: number): boolean
	local profile = profiles[player]
	return profile ~= nil and profile.Coins >= amount
end

local function save(player: Player)
	local profile = profiles[player]
	if not profile or not storeOk or not loaded[player] then
		return
	end
	retry(function()
		store:UpdateAsync(key(player), function()
			return profile
		end)
		return true
	end, 3)
end

local function onPlayerAdded(player: Player)
	local profile: Profile
	if storeOk and not (RunService:IsStudio() and game.GameId == 0) then
		local ok, data = retry(function()
			return store:GetAsync(key(player))
		end, 3)
		if ok then
			profile = reconcile(data, defaultProfile())
		else
			profile = defaultProfile()
			Net.Event("Notify"):FireClient(player, { Kind = "Error", Text = "No se pudo cargar tu progreso. Se usará un perfil temporal." })
		end
	else
		profile = defaultProfile()
	end
	if not player.Parent then
		return
	end
	profiles[player] = profile
	loaded[player] = true
	makeLeaderstats(player, profile)
	DataService.Touch(player)
end

local function onPlayerRemoving(player: Player)
	save(player)
	profiles[player] = nil
	loaded[player] = nil
end

function DataService.Start()
	Players.PlayerAdded:Connect(onPlayerAdded)
	Players.PlayerRemoving:Connect(onPlayerRemoving)
	for _, p in Players:GetPlayers() do
		task.spawn(onPlayerAdded, p)
	end
	Net.Function("GetProfile").OnServerInvoke = function(player: Player)
		local p = DataService.WaitFor(player)
		if not p then
			return nil
		end
		return {
			Coins = p.Coins,
			BoxStyle = p.BoxStyle,
			Boxing = p.Boxing,
			Shooting = p.Shooting,
			Art = p.Art,
			Roulette = p.Roulette,
			Magnate = p.Magnate,
			SecretFound = p.SecretFound,
		}
	end
	task.spawn(function()
		while true do
			task.wait(120)
			for player in profiles do
				task.spawn(save, player)
			end
		end
	end)
	game:BindToClose(function()
		local pending = 0
		for player in profiles do
			pending += 1
			task.spawn(function()
				save(player)
				pending -= 1
			end)
		end
		local t = 0
		while pending > 0 and t < 25 do
			t += task.wait(0.2)
		end
	end)
end

return DataService
