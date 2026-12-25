# Data sources and third-party notices

Salvatore Megna, *La valutazione del rischio nelle assicurazioni RC auto*, 2026. The [technical guide](TECHNICAL.md) describes the French analysis. The terms below apply to the individual third-party materials identified here. They grant no additional licence for the author's work.

## Scope and contributions

Salvatore Megna defined the research question and reviewed the analytical choices and interpretation. This edition presents a reduced set of portfolio summaries from the bilingual study. The project relates policy-level prediction errors to group offsets and to bounds on the portfolio error under changing exposure weights. It uses established statistical methods. The dashboard, analysis code and explanatory graphics were developed for this project. AI tools assisted with implementation, debugging, numerical checks, editing, translation and visual design. The checks in this repository can be run independently.

## French motor liability data

The dashboards and the opening figures use aggregate results from a study of 544,206 policies selected from **freMTPL2**. The original source is a French insurer whose identity is undisclosed. The two inputs were [freMTPL2freq and freMTPL2sev](https://dutangc.github.io/CASdatasets/reference/freMTPL.html) from Christophe Dutang and Arthur Charpentier (2026), [CASdatasets](https://dutangc.github.io/CASdatasets/), R package 1.2-1. The source documents the approximate observation period as 2011–2013. Amounts are those recorded at valuation, and some are fixed under the French IRSA–IDA convention.

The package lists GPL version 2 or later. The related [Recherche Data Gouv deposit](https://doi.org/10.57745/P0KHAG) by Christophe Dutang, Arthur Charpentier and Ewen Gallic (2024) lists Etalab Open Licence 2.0 for that deposit. These records describe different distributions. The original package, policy records and individual claims are excluded. Consult the terms of the specific source before obtaining or redistributing it.

## Included third-party components

The two offline dashboards carry the corresponding notices in the HTML itself. The full texts below come from the component files used to build these dashboards. The car illustration was created for this project.

### Source Sans 3

The dashboards embed three weights of [Adobe Source Sans 3](https://github.com/adobe-fonts/source-sans).

```text
Copyright 2010-2024 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. All Rights Reserved. Source is a trademark of Adobe in the United States and/or other countries.

This Font Software is licensed under the SIL Open Font License, Version 1.1.

This license is copied below, and is also available with a FAQ at: http://scripts.sil.org/OFL


-----------------------------------------------------------
SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
-----------------------------------------------------------

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide
development of collaborative font projects, to support the font creation
efforts of academic and linguistic communities, and to provide a free and
open framework in which fonts may be shared and improved in partnership
with others.

The OFL allows the licensed fonts to be used, studied, modified and
redistributed freely as long as they are not sold by themselves. The
fonts, including any derivative works, can be bundled, embedded, 
redistributed and/or sold with any software provided that any reserved
names are not used by derivative works. The fonts and derivatives,
however, cannot be released under any other type of license. The
requirement for fonts to remain under this license does not apply
to any document created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright
Holder(s) under this license and clearly marked as such. This may
include source files, build scripts and documentation.

"Reserved Font Name" refers to any names specified as such after the
copyright statement(s).

"Original Version" refers to the collection of Font Software components as
distributed by the Copyright Holder(s).

"Modified Version" refers to any derivative made by adding to, deleting,
or substituting -- in part or in whole -- any of the components of the
Original Version, by changing formats or by porting the Font Software to a
new environment.

"Author" refers to any designer, engineer, programmer, technical
writer or other person who contributed to the Font Software.

PERMISSION & CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining
a copy of the Font Software, to use, study, copy, merge, embed, modify,
redistribute, and sell modified and unmodified copies of the Font
Software, subject to the following conditions:

1) Neither the Font Software nor any of its individual components,
in Original or Modified Versions, may be sold by itself.

2) Original or Modified Versions of the Font Software may be bundled,
redistributed and/or sold with any software, provided that each copy
contains the above copyright notice and this license. These can be
included either as stand-alone text files, human-readable headers or
in the appropriate machine-readable metadata fields within text or
binary files as long as those fields can be easily viewed by the user.

3) No Modified Version of the Font Software may use the Reserved Font
Name(s) unless explicit written permission is granted by the corresponding
Copyright Holder. This restriction only applies to the primary font name as
presented to the users.

4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
Software shall not be used to promote, endorse or advertise any
Modified Version, except to acknowledge the contribution(s) of the
Copyright Holder(s) and the Author(s) or with their explicit written
permission.

5) The Font Software, modified or unmodified, in part or in whole,
must be distributed entirely under this license, and must not be
distributed under any other license. The requirement for fonts to
remain under this license does not apply to any document created
using the Font Software.

TERMINATION
This license becomes null and void if any of the above conditions are
not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
OTHER DEALINGS IN THE FONT SOFTWARE.
```

### Vivus 0.4.6

[Vivus](https://github.com/maxwellito/vivus) animates the technical drawing of the car.

```text
The MIT License (MIT)

Copyright (c) maxwellito

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```

### Natural Earth and World Atlas 2.0.2

The metropolitan France outline, including Corsica, is derived from [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) public-domain map data via [World Atlas](https://github.com/topojson/world-atlas).

```text
Copyright 2013-2019 Michael Bostock

Permission to use, copy, modify, and/or distribute this software for any purpose
with or without fee is hereby granted, provided that the above copyright notice
and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
```

## Publication credits · Crediti editoriali

Salvatore Megna, 2026. The cover illustration was generated with OpenAI’s image generation tool for this project. It is an illustration, independent of the empirical results. The figures use the study’s data. AI tools also assisted with the English edition and editorial review.

Salvatore Megna, 2026. L’illustrazione di copertina è stata generata con lo strumento di OpenAI per questo progetto. I grafici derivano dai dati dello studio. Strumenti di intelligenza artificiale hanno assistito anche nella traduzione inglese e nella revisione editoriale.
