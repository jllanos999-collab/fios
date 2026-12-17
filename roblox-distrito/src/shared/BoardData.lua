--!strict
-- Tablero de "Magnate": juego de compra-venta de propiedades ambientado en Distrito Neón.

export type Space = {
	Name: string,
	Kind: string, -- Start | Property | Station | Utility | Chance | Tax | Jail | Free | GoToJail
	Group: string?,
	Price: number?,
	Rent: { number }?,
	HouseCost: number?,
	Amount: number?,
}

export type Card = {
	Text: string,
	Kind: string, -- Money | MoveTo | MoveBy | Jail | JailFree | Repairs | Collect | PayEach | NearestStation
	Amount: number?,
	Target: number?,
	House: number?,
	Hotel: number?,
}

local BoardData = {}

BoardData.Groups = {
	Marron = { Display = "Marrón", Color = Color3.fromRGB(150, 92, 60), HouseCost = 50 },
	Celeste = { Display = "Celeste", Color = Color3.fromRGB(120, 210, 255), HouseCost = 50 },
	Rosa = { Display = "Rosa", Color = Color3.fromRGB(240, 110, 200), HouseCost = 100 },
	Naranja = { Display = "Naranja", Color = Color3.fromRGB(255, 150, 40), HouseCost = 100 },
	Rojo = { Display = "Rojo", Color = Color3.fromRGB(225, 50, 60), HouseCost = 150 },
	Azul = { Display = "Azul", Color = Color3.fromRGB(50, 90, 220), HouseCost = 200 },
}

local function prop(name: string, group: string, price: number): Space
	local base = math.max(2, math.floor(price / 12))
	return {
		Name = name,
		Kind = "Property",
		Group = group,
		Price = price,
		HouseCost = BoardData.Groups[group].HouseCost,
		-- renta: [sin casas, 1, 2, 3, 4 casas, hotel]
		Rent = { base, base * 5, base * 14, base * 36, base * 48, base * 60 },
	}
end

BoardData.Spaces = {
	[0] = { Name = "Salida", Kind = "Start" },
	prop("Callejón Óxido", "Marron", 60),
	{ Name = "Suerte", Kind = "Chance" },
	prop("Pasaje Ladrillo", "Marron", 60),
	{ Name = "Multa de Tránsito", Kind = "Tax", Amount = 100 },
	prop("Calle Farol", "Marron", 80),
	{ Name = "Metro Norte", Kind = "Station", Price = 200 },
	prop("Avenida Cristal", "Celeste", 100),
	{ Name = "Cárcel", Kind = "Jail" },
	prop("Paseo Espejo", "Celeste", 100),
	prop("Bulevar Prisma", "Celeste", 120),
	{ Name = "Central Eléctrica", Kind = "Utility", Price = 150 },
	prop("Plaza Mercado", "Rosa", 140),
	{ Name = "Suerte", Kind = "Chance" },
	{ Name = "Metro Este", Kind = "Station", Price = 200 },
	prop("Calle Puesto", "Rosa", 140),
	{ Name = "Parque Libre", Kind = "Free" },
	prop("Ronda Lienzo", "Rosa", 160),
	prop("Avenida Ring", "Naranja", 180),
	prop("Calle Gancho", "Naranja", 180),
	{ Name = "Metro Sur", Kind = "Station", Price = 200 },
	prop("Paseo Campeón", "Naranja", 200),
	{ Name = "Suerte", Kind = "Chance" },
	prop("Mirador Jaula", "Rojo", 220),
	{ Name = "Ve a la Cárcel", Kind = "GoToJail" },
	prop("Bulevar Diana", "Rojo", 220),
	prop("Torre Mira", "Rojo", 240),
	{ Name = "Metro Oeste", Kind = "Station", Price = 200 },
	prop("Calle Sereno", "Azul", 300),
	{ Name = "Impuesto de Lujo", Kind = "Tax", Amount = 150 },
	prop("Terraza Neón", "Azul", 320),
	prop("Ático Magnate", "Azul", 400),
} :: { [number]: Space }

BoardData.Count = 32
BoardData.JailIndex = 8
BoardData.Stations = { 6, 14, 20, 27 }

BoardData.Cards = {
	{ Text = "Ganaste el torneo de boxeo del barrio. Cobra $150.", Kind = "Money", Amount = 150 },
	{ Text = "Vendiste una pintura en la galería. Cobra $100.", Kind = "Money", Amount = 100 },
	{ Text = "Error del banco a tu favor. Cobra $75.", Kind = "Money", Amount = 75 },
	{ Text = "Multa por estacionar en la plaza. Paga $50.", Kind = "Money", Amount = -50 },
	{ Text = "Rompiste una diana en la zona de tiro. Paga $80.", Kind = "Money", Amount = -80 },
	{ Text = "Reparaciones: paga $25 por casa y $100 por hotel.", Kind = "Repairs", House = 25, Hotel = 100 },
	{ Text = "Avanza hasta la Salida.", Kind = "MoveTo", Target = 0 },
	{ Text = "Avanza hasta el Ático Magnate.", Kind = "MoveTo", Target = 31 },
	{ Text = "Avanza hasta Avenida Ring.", Kind = "MoveTo", Target = 18 },
	{ Text = "Ve directo a la Cárcel. No pases por la Salida.", Kind = "Jail" },
	{ Text = "Retrocede 3 casillas.", Kind = "MoveBy", Amount = -3 },
	{ Text = "Toma el Metro más cercano.", Kind = "NearestStation" },
	{ Text = "¡Es tu cumpleaños! Cada jugador te da $25.", Kind = "Collect", Amount = 25 },
	{ Text = "Invitas una ronda en el Salón: paga $20 a cada jugador.", Kind = "PayEach", Amount = 20 },
	{ Text = "Pase de abogado: sales gratis de la cárcel (guárdala).", Kind = "JailFree" },
} :: { Card }

function BoardData.StationRent(owned: number): number
	return 25 * 2 ^ (owned - 1)
end

return BoardData
