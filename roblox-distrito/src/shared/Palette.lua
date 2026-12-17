--!strict
-- Paleta de la galería y codificación compacta de lienzos.
-- Cada píxel es 1 carácter (índice de color en base 32), así un lienzo 32x32 ocupa 1024 bytes.

local Palette = {}

Palette.Colors = {
	Color3.fromRGB(255, 255, 255), Color3.fromRGB(214, 214, 214), Color3.fromRGB(150, 150, 150), Color3.fromRGB(90, 90, 96),
	Color3.fromRGB(40, 40, 46), Color3.fromRGB(12, 12, 16), Color3.fromRGB(120, 72, 44), Color3.fromRGB(176, 118, 74),
	Color3.fromRGB(240, 196, 160), Color3.fromRGB(255, 226, 200), Color3.fromRGB(120, 10, 30), Color3.fromRGB(220, 40, 50),
	Color3.fromRGB(255, 110, 90), Color3.fromRGB(255, 150, 40), Color3.fromRGB(255, 205, 50), Color3.fromRGB(255, 244, 140),
	Color3.fromRGB(190, 230, 60), Color3.fromRGB(90, 200, 80), Color3.fromRGB(30, 130, 70), Color3.fromRGB(20, 80, 60),
	Color3.fromRGB(60, 220, 200), Color3.fromRGB(40, 160, 220), Color3.fromRGB(30, 90, 200), Color3.fromRGB(26, 40, 120),
	Color3.fromRGB(120, 80, 220), Color3.fromRGB(180, 110, 255), Color3.fromRGB(240, 120, 220), Color3.fromRGB(255, 180, 220),
	Color3.fromRGB(140, 40, 110), Color3.fromRGB(200, 170, 120), Color3.fromRGB(100, 120, 140), Color3.fromRGB(170, 200, 230),
}

local ALPHABET = "0123456789abcdefghijklmnopqrstuv"
Palette.Alphabet = ALPHABET

local charToIndex: { [string]: number } = {}
for i = 1, #ALPHABET do
	charToIndex[string.sub(ALPHABET, i, i)] = i
end

function Palette.CharFor(index: number): string
	return string.sub(ALPHABET, index, index)
end

function Palette.IndexOf(char: string): number
	return charToIndex[char] or 1
end

function Palette.ColorOf(char: string): Color3
	return Palette.Colors[charToIndex[char] or 1]
end

function Palette.Blank(size: number): string
	return string.rep("0", size * size)
end

-- Valida que un lienzo tenga el tamaño correcto y solo caracteres de la paleta.
function Palette.IsValid(data: any, size: number): boolean
	if typeof(data) ~= "string" then
		return false
	end
	if #data ~= size * size then
		return false
	end
	return string.match(data, "^[0-9a-v]+$") ~= nil
end

export type Run = { x: number, y: number, len: number, color: Color3 }

-- Agrupa píxeles consecutivos del mismo color por fila (menos Frames = mejor rendimiento).
function Palette.Runs(data: string, size: number): { Run }
	local runs: { Run } = {}
	for y = 0, size - 1 do
		local x = 0
		while x < size do
			local c = string.sub(data, y * size + x + 1, y * size + x + 1)
			local len = 1
			while x + len < size and string.sub(data, y * size + x + len + 1, y * size + x + len + 1) == c do
				len += 1
			end
			table.insert(runs, { x = x, y = y, len = len, color = Palette.ColorOf(c) })
			x += len
		end
	end
	return runs
end

-- Dibuja un lienzo dentro de un GuiObject (sirve para SurfaceGui y para la UI).
function Palette.Render(container: GuiObject, data: string, size: number)
	local holder = container:FindFirstChild("PixelHolder")
	if holder then
		holder:Destroy()
	end
	local h = Instance.new("Frame")
	h.Name = "PixelHolder"
	h.BackgroundTransparency = 1
	h.Size = UDim2.fromScale(1, 1)
	h.Parent = container
	local cell = 1 / size
	for _, run in Palette.Runs(data, size) do
		local f = Instance.new("Frame")
		f.BorderSizePixel = 0
		f.BackgroundColor3 = run.color
		f.Position = UDim2.fromScale(run.x * cell, run.y * cell)
		-- +0.002 evita líneas finas entre filas por redondeo
		f.Size = UDim2.fromScale(run.len * cell + 0.002, cell + 0.002)
		f.Parent = h
	end
end

return Palette
