-- Galería: reclamar puesto, pintar en lienzo 32x32, exponer, vender obras y recibir propinas.

local Players = game:GetService("Players")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local Palette = require(Shared.Palette)
local DataService = require(script.Parent.DataService)
local ActivityService = require(script.Parent.ActivityService)

local G = Config.Gallery
local GalleryService = {}

local booths = {}
local ownerOf = {} -- [Player] = booth
local lastAction = {} -- [Player] = time

local ACCENTS = {
	Color3.fromRGB(255, 72, 160), Color3.fromRGB(84, 196, 255), Color3.fromRGB(255, 206, 84),
	Color3.fromRGB(150, 110, 255), Color3.fromRGB(90, 255, 170), Color3.fromRGB(255, 120, 60),
}

local function cleanText(player: Player, text: string, maxLen: number): string
	text = string.sub(text, 1, maxLen)
	text = string.gsub(text, "[%c]", "")
	local ok, filtered = pcall(function()
		local result = game:GetService("TextService"):FilterStringAsync(text, player.UserId)
		return result:GetNonChatStringForBroadcastAsync()
	end)
	if ok and filtered then
		return filtered
	end
	return "Sin título"
end

local function renderSlot(booth, i: number)
	local slotInfo = booth.Info.Slots[i]
	local art = booth.Slots[i]
	local surface = slotInfo.Surface
	local empty = surface:FindFirstChild("Empty") :: TextLabel?
	local holder = surface:FindFirstChild("PixelHolder")
	if art then
		Palette.Render(surface, art.Data, G.CanvasSize)
		if empty then
			empty.Visible = false
		end
		slotInfo.Caption.Text = string.format("«%s» · %d %s", art.Title, art.Price, Config.Currency)
		slotInfo.BuyPrompt.Enabled = art.Price > 0
		slotInfo.BuyPrompt.ObjectText = "«" .. art.Title .. "»"
		slotInfo.BuyPrompt.ActionText = "Comprar · " .. art.Price .. " " .. Config.Currency
	else
		if holder then
			holder:Destroy()
		end
		if empty then
			empty.Visible = true
		end
		slotInfo.Caption.Text = ""
		slotInfo.BuyPrompt.Enabled = false
	end
end

-- El cliente usa este atributo para mostrar u ocultar avisos según quién mira.
local function setOwnerAttr(info, userId: number?)
	info.PaintPrompt:SetAttribute("OwnerId", userId)
	info.TipPrompt:SetAttribute("OwnerId", userId)
	for _, s in info.Slots do
		s.BuyPrompt:SetAttribute("OwnerId", userId)
	end
end

local function renderBooth(booth)
	local info = booth.Info
	local owner = booth.Owner
	if owner then
		info.NameLabel.Text = "Galería de " .. owner.DisplayName
		local profile = DataService.Get(owner)
		info.StatsLabel.Text = if profile then string.format("Vendidas %d · Propinas %d", profile.Art.Sold, profile.Art.Tips) else ""
		info.ClaimPrompt.Enabled = false
		info.PaintPrompt.Enabled = true
		info.TipPrompt.Enabled = true
		for _, a in info.Accent do
			a.Color = booth.Accent
		end
		info.Carpet.Color = booth.Accent:Lerp(Color3.fromRGB(40, 36, 46), 0.65)
		setOwnerAttr(info, owner.UserId)
	else
		info.NameLabel.Text = "Puesto libre"
		info.StatsLabel.Text = ""
		info.ClaimPrompt.Enabled = true
		info.PaintPrompt.Enabled = false
		info.TipPrompt.Enabled = false
		for _, a in info.Accent do
			a.Color = Color3.fromRGB(120, 120, 130)
		end
		info.Carpet.Color = Color3.fromRGB(70, 60, 80)
		setOwnerAttr(info, nil)
	end
	for i = 1, G.SlotsPerBooth do
		renderSlot(booth, i)
	end
end

local function savePortfolio(booth)
	local owner = booth.Owner
	local profile = owner and DataService.Get(owner)
	if not profile then
		return
	end
	local list = {}
	for i = 1, G.SlotsPerBooth do
		local art = booth.Slots[i]
		if art then
			list[i] = { Title = art.Title, Price = art.Price, Data = art.Data }
		end
	end
	-- el DataStore no admite huecos en arrays: guardamos como lista con índice
	local packed = {}
	for i = 1, G.SlotsPerBooth do
		if list[i] then
			table.insert(packed, { Slot = i, Title = list[i].Title, Price = list[i].Price, Data = list[i].Data })
		end
	end
	profile.Portfolio = packed :: any
end

local function release(booth)
	local owner = booth.Owner
	if owner then
		ownerOf[owner] = nil
	end
	booth.Owner = nil
	booth.Slots = {}
	renderBooth(booth)
end

local function claim(booth, player: Player)
	if booth.Owner then
		return
	end
	if ownerOf[player] then
		ActivityService.Notify(player, "Ya tienes un puesto en la galería.")
		return
	end
	booth.Owner = player
	booth.Accent = ACCENTS[math.random(1, #ACCENTS)]
	booth.Slots = {}
	ownerOf[player] = booth
	local profile = DataService.Get(player)
	if profile then
		for _, entry in profile.Portfolio :: any do
			local slot = entry.Slot
			if typeof(slot) == "number" and slot >= 1 and slot <= G.SlotsPerBooth and Palette.IsValid(entry.Data, G.CanvasSize) then
				booth.Slots[slot] = { Title = entry.Title, Price = entry.Price, Data = entry.Data }
			end
		end
	end
	renderBooth(booth)
	ActivityService.Notify(player, "¡Puesto reclamado! Pulsa [F] en el podio para pintar.", "Success")
end

local function rateLimited(player: Player, gap: number): boolean
	local now = os.clock()
	if lastAction[player] and now - lastAction[player] < gap then
		return true
	end
	lastAction[player] = now
	return false
end

local function buy(booth, slot: number, buyer: Player)
	local art = booth.Slots[slot]
	local artist = booth.Owner
	if not art or not artist then
		return
	end
	if buyer == artist then
		ActivityService.Notify(buyer, "No puedes comprar tu propia obra.")
		return
	end
	if rateLimited(buyer, 1) then
		return
	end
	local bp = DataService.Get(buyer)
	if not bp then
		return
	end
	if #bp.Collection >= G.MaxCollection then
		ActivityService.Notify(buyer, "Tu colección está llena (" .. G.MaxCollection .. " obras).", "Error")
		return
	end
	if not DataService.CanAfford(buyer, art.Price) then
		ActivityService.Notify(buyer, "No tienes suficientes " .. Config.Currency .. ".", "Error")
		return
	end
	DataService.AddCoins(buyer, -art.Price, "Compraste «" .. art.Title .. "»")
	table.insert(bp.Collection, { Title = art.Title, Artist = artist.DisplayName, Data = art.Data })
	DataService.Touch(buyer)
	local ap = DataService.Get(artist)
	if ap then
		ap.Art.Sold += 1
		ap.Art.Earned += art.Price
	end
	DataService.AddCoins(artist, art.Price, buyer.DisplayName .. " compró «" .. art.Title .. "»")
	booth.Slots[slot] = nil
	savePortfolio(booth)
	renderBooth(booth)
	ActivityService.NotifyAll(string.format("🖼 %s compró «%s» de %s por %d %s", buyer.DisplayName, art.Title, artist.DisplayName, art.Price, Config.Currency), "Event")
end

local function tip(booth, from: Player, amount: number)
	local artist = booth.Owner
	if not artist or artist == from then
		return
	end
	if not table.find(G.TipAmounts, amount) then
		return
	end
	if rateLimited(from, 1) then
		return
	end
	if not DataService.CanAfford(from, amount) then
		ActivityService.Notify(from, "No tienes suficientes " .. Config.Currency .. ".", "Error")
		return
	end
	DataService.AddCoins(from, -amount, "Propina para " .. artist.DisplayName)
	local ap = DataService.Get(artist)
	if ap then
		ap.Art.Tips += amount
	end
	DataService.AddCoins(artist, amount, "💝 Propina de " .. from.DisplayName)
	renderBooth(booth)
end

function GalleryService.Start(galleryInfo)
	for _, info in galleryInfo.Booths do
		local booth = { Info = info, Owner = nil, Slots = {}, Accent = ACCENTS[1] }
		table.insert(booths, booth)
		info.PaintPrompt:SetAttribute("OwnerOnly", true)
		info.TipPrompt:SetAttribute("OthersOnly", true)
		for i, s in info.Slots do
			s.BuyPrompt:SetAttribute("OthersOnly", true)
			s.BuyPrompt.Triggered:Connect(function(player)
				buy(booth, i, player)
			end)
		end
		info.ClaimPrompt.Triggered:Connect(function(player)
			claim(booth, player)
		end)
		info.PaintPrompt.Triggered:Connect(function(player)
			if booth.Owner ~= player then
				ActivityService.Notify(player, "Este no es tu puesto.")
				return
			end
			local slots = {}
			for i = 1, G.SlotsPerBooth do
				local art = booth.Slots[i]
				slots[i] = if art then { Title = art.Title, Price = art.Price, Data = art.Data } else false
			end
			Net.Event("GalleryOpenPaint"):FireClient(player, { Booth = info.Index, Slots = slots })
		end)
		info.TipPrompt.Triggered:Connect(function(player)
			if booth.Owner and booth.Owner ~= player then
				Net.Event("GalleryAction"):FireClient(player, { Kind = "TipMenu", Booth = info.Index, Artist = booth.Owner.DisplayName, Amounts = G.TipAmounts })
			end
		end)
		renderBooth(booth)
	end

	Net.Event("GallerySubmit").OnServerEvent:Connect(function(player, slot, title, price, data)
		local booth = ownerOf[player]
		if not booth then
			return
		end
		if typeof(slot) ~= "number" or slot % 1 ~= 0 or slot < 1 or slot > G.SlotsPerBooth then
			return
		end
		if typeof(title) ~= "string" or typeof(price) ~= "number" or price ~= price then
			return
		end
		if not Palette.IsValid(data, G.CanvasSize) then
			return
		end
		if rateLimited(player, 2) then
			ActivityService.Notify(player, "Espera un momento antes de publicar otra obra.")
			return
		end
		price = math.clamp(math.floor(price), 0, G.MaxPrice)
		local clean = cleanText(player, if #title > 0 then title else "Sin título", 28)
		booth.Slots[slot] = { Title = clean, Price = price, Data = data }
		savePortfolio(booth)
		renderBooth(booth)
		ActivityService.Notify(player, "¡Obra «" .. clean .. "» expuesta!", "Success")
	end)

	Net.Event("GalleryAction").OnServerEvent:Connect(function(player, kind, a, b)
		if kind == "Tip" and typeof(a) == "number" and typeof(b) == "number" then
			local booth = booths[a]
			local root = ActivityService.Root(player)
			if booth and root and (root.Position - booth.Info.Carpet.Position).Magnitude < 25 then
				tip(booth, player, b)
			end
		elseif kind == "Remove" and typeof(a) == "number" then
			local booth = ownerOf[player]
			if booth and booth.Slots[a] then
				booth.Slots[a] = nil
				savePortfolio(booth)
				renderBooth(booth)
			end
		elseif kind == "Release" then
			local booth = ownerOf[player]
			if booth then
				release(booth)
				ActivityService.Notify(player, "Dejaste tu puesto. Tus obras quedan guardadas en tu portafolio.")
			end
		end
	end)

	galleryInfo.CollectionPrompt.Triggered:Connect(function(player)
		local profile = DataService.Get(player)
		if profile then
			Net.Event("GalleryCollection"):FireClient(player, profile.Collection)
		end
	end)

	DataService.OnChanged(function(player)
		local booth = ownerOf[player]
		if booth then
			local profile = DataService.Get(player)
			if profile then
				booth.Info.StatsLabel.Text = string.format("Vendidas %d · Propinas %d", profile.Art.Sold, profile.Art.Tips)
			end
		end
	end)

	Players.PlayerRemoving:Connect(function(player)
		local booth = ownerOf[player]
		if booth then
			release(booth)
		end
		lastAction[player] = nil
	end)
end

return GalleryService
