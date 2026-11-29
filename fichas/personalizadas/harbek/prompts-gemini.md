# Harbek: prompts para o Gemini

Mesmo estilo das artes das classes (`notas/prompts-artes.md`): traço a nanquim do Shadowdark, só que com cor chapada por cima, em poucas cores. Mande a foto da miniatura junto com o prompt, como referência de pose, cores e equipamento.

Salve o resultado nesta pasta como `retrato.png` e rode `python fichas/personalizadas/harbek/gerar.py`. O script põe o retrato no lugar do escudo com a runa e recorta em círculo. Sem `retrato.png`, a ficha fica com o escudo.

## Prompt

Use a composição **Para a ficha** (busto, cabe no círculo). A composição **Arte inteira** é o corpo todo, como as artes das classes, para guardar ou imprimir à parte. Gere as duas na mesma conversa: depois da primeira, mande "Same character, same style, same rules. New composition:" + a outra composição.

```text
Pen-and-ink illustration for an old-school fantasy RPG rulebook, in the gritty OSR style of books like Shadowdark: bold black ink lines, heavy solid blacks, crosshatching and stippling for shadows, rough hand-drawn texture, high contrast.

Color: the ink drawing does all the shading. Add color only as flat, slightly uneven washes on top of the ink, like a hand-colored woodcut or an old printed game book. Limited muted palette: deep sea blue, golden yellow, cold silver grey, warm red-brown leather, pale skin. No gradients, no glow, no painterly rendering, no 3D look.

Background: pure flat white (#FFFFFF) everywhere outside the drawing. No paper texture, no beige, no gradient, no vignette, no frame, no border.

No text, no letters, no logo, no signature, no watermark.

Reference: the attached photo is a painted miniature of this exact character. Copy its pose, colors, hair, beard, armor, cloak and shield. Draw it as a living character, not as a miniature: no base, no plastic look.

Character: Dwarf Sea Wolf
Harbek, "Beast of the North". A dwarf raider who arrives with the tide and leaves with the plunder, fights shoulder to shoulder behind the shield wall, prays to old nameless gods and does not fear death.
Short, stocky and very broad. Blond hair shaved on the sides, with a thick crest on top pulled back. A huge golden-yellow beard in heavy braids down to the belt. Pale weathered skin, sunburned nose, fierce frown. Bare muscular arms with red-brown leather bracers. Silver scale armor over the chest and belly, with a blue tunic under it. A deep blue cloak hanging from the shoulders. A round wooden shield with a thick silver metal rim, raised high in the left hand. A heavy hand axe in the right fist, low and ready.

Composition: [COMPOSIÇÃO]
```

**Para a ficha** (troque `[COMPOSIÇÃO]` por isto):

```text
Head and shoulders with the top of the raised shield, centered, square 1:1 format. Keep the face in the middle of the image, with empty white space around the figure, so it can be cropped into a circle.
```

**Arte inteira:**

```text
One character, full body, dynamic pose, centered, vertical 3:4 format, with empty space around the figure. Standing on a few rough rocks; loose ink splatter or a few sea-spray strokes at the base are fine, but no scenery box.
```

**Martelo.** A miniatura usa um martelo, mas a ficha usa a machadinha (o Lobo do Mar não tem martelo na lista de armas). Para a arte igual à miniatura, troque "A heavy hand axe in the right fist" por "A heavy warhammer with a big square head in the right fist, resting on the ground".

## Molduras (opcional)

As molduras da ficha já são desenhadas em vetor pelo script (fios, runas, escudos nos cantos, ondas e o barco). Se quiser trocar algum enfeite por arte do Gemini, peça peças **soltas**, não a página inteira, que fica difícil encaixar nas caixas:

```text
A single decorative corner ornament for a fantasy character sheet: Norse knotwork interlace forming an L-shaped corner, with a small dragon head at the tip, black ink on pure white background, clean lines, no shading, no text. Square 1:1.
```

```text
A horizontal decorative banner for a fantasy character sheet: a viking longship with a dragon prow and a row of round shields on the side, sailing on stylized curling waves, black ink on pure white background, clean lines, no text. Wide 4:1 format.
```
