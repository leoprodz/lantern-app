/*
 * Small, self-contained illustrations for the first step of a Lantern trail.
 * They are deliberately inline SVGs so a story can load before the image
 * files do. The drawings share one warm, engraved print language: charcoal
 * paper, honey light, and one red mark where the story turns.
 */
(function (root) {
  const common = `
    <defs>
      <linearGradient id="paper" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#131417"/><stop offset=".58" stop-color="#211c1a"/><stop offset="1" stop-color="#0b0c0e"/>
      </linearGradient>
      <radialGradient id="honey" cx="50%" cy="45%" r="62%">
        <stop offset="0" stop-color="#ffc875" stop-opacity=".92"/><stop offset=".31" stop-color="#d89443" stop-opacity=".42"/><stop offset="1" stop-color="#4a2d1e" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="wood" x1="0" y1="0" x2="0" y2="1">
        <stop stop-color="#36231b"/><stop offset=".45" stop-color="#1c1513"/><stop offset="1" stop-color="#0d0e10"/>
      </linearGradient>
      <linearGradient id="brass" x1="0" y1="0" x2="1" y2="1">
        <stop stop-color="#6f4828"/><stop offset=".4" stop-color="#f0b25c"/><stop offset=".7" stop-color="#8d572b"/><stop offset="1" stop-color="#2b211c"/>
      </linearGradient>
      <linearGradient id="cloth" x1="0" y1="0" x2="1" y2="1">
        <stop stop-color="#e1a54f"/><stop offset=".48" stop-color="#9c602e"/><stop offset="1" stop-color="#4a2e26"/>
      </linearGradient>
      <linearGradient id="red" x1="0" y1="0" x2="1" y2="1">
        <stop stop-color="#c74b3b"/><stop offset=".5" stop-color="#6e2526"/><stop offset="1" stop-color="#2a171a"/>
      </linearGradient>
      <pattern id="hatch" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(18)">
        <path d="M0 0V9 M4 0V9" stroke="#e7b66a" stroke-opacity=".15" stroke-width="1"/>
      </pattern>
      <pattern id="fineHatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(-28)">
        <path d="M0 0V7" stroke="#efc27b" stroke-opacity=".17" stroke-width=".8"/>
      </pattern>
      <filter id="grain" x="-20%" y="-20%" width="140%" height="140%">
        <feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="11" result="noise"/>
        <feColorMatrix in="noise" type="saturate" values="0" result="mono"/>
        <feComponentTransfer in="mono"><feFuncA type="table" tableValues="0 .12"/></feComponentTransfer>
        <feBlend in="SourceGraphic" mode="screen"/>
      </filter>
      <filter id="soft" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="13"/>
      </filter>
    </defs>`;

  const frame = (body, label) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 380" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">${common}${body}<rect x="8" y="8" width="704" height="364" rx="3" fill="none" stroke="#d59a50" stroke-opacity=".55"/><path d="M17 23H250M470 357H703" stroke="#f0b56c" stroke-opacity=".45"/><title>${label}</title></svg>`;

  const coat = frame(`
    <rect width="720" height="380" fill="url(#paper)"/>
    <path d="M0 265 Q130 236 273 252T520 240T720 251V380H0Z" fill="url(#wood)"/>
    <path d="M0 279 Q130 250 273 266T520 254T720 265" fill="none" stroke="#70452b" stroke-width="3" opacity=".65"/>
    <path d="M0 294 Q125 266 270 283T514 272T720 284M0 321Q170 297 315 314t225-11 180 7M0 349Q130 325 280 341t280-12 160 3" fill="none" stroke="#9a6035" stroke-width="2" opacity=".32"/>
    <ellipse cx="531" cy="178" rx="224" ry="190" fill="url(#honey)" opacity=".64" filter="url(#soft)"/>
    <g transform="translate(242 50) rotate(-9 0 140)">
      <path d="M-42 12L-123 42L-205 167L-141 205L-94 136L-108 274Q0 298 110 270L92 135L149 196L206 143L125 41L42 12Z" fill="#150f0a" transform="translate(0 12)"/>
      <path id="robe" d="M-42 12L-123 42L-205 167L-141 205L-94 136L-108 274Q0 298 110 270L92 135L149 196L206 143L125 41L42 12Z" fill="url(#cloth)" stroke="#efc276" stroke-width="3"/>
      <path d="M-120 47L-172 184M-89 35L-78 276M-48 28L-40 279M50 28L45 279M92 35L81 275M120 46L179 166" stroke="#652e23" opacity=".78" stroke-width="16" fill="none"/>
      <path d="M-117 47L-169 184M-86 35L-75 276M-45 28L-37 279M53 28L48 279M95 35L84 275M123 46L182 166M-107 258Q0 282 107 254M-196 154L-134 191M139 184L195 133" stroke="#ffc66c" stroke-width="3" fill="none"/>
      <path d="M-43 12Q-7 -2 42 12L1 75Z" fill="#261b15" stroke="#e2af6c" stroke-width="4"/>
      <path d="M-42 12L-61 48L-13 85L0 72L15 84L61 43L42 12L0 71Z" fill="#ad682f" stroke="#f3c780" stroke-width="3"/>
      <path d="M0 74L-3 282M-94 136L-103 70M92 135L111 66" stroke="#4a2718" stroke-width="6"/>
      <path d="M-10 87L-14 278M12 88L9 278" stroke="#ffd490" stroke-width="2" stroke-dasharray="4 4"/>
      <path d="M33 101Q41 80 51 95Q67 83 72 109L84 120L70 123Q70 149 59 138L53 165L45 132L28 144L34 125L22 108Z" fill="#78291d"/>
      <g fill="#80251a"><circle cx="76" cy="87" r="4"/><circle cx="44" cy="157" r="4"/><circle cx="73" cy="148" r="6"/></g>

    </g>
    <g transform="translate(531 123)">
      <ellipse cx="0" cy="118" rx="57" ry="10" fill="#08090b" opacity=".65"/>
      <path d="M-42 102 V31 Q-40 16 -26 10 H26 Q40 16 42 31 V102Z" fill="url(#brass)" stroke="#dfaa5c" stroke-width="2"/>
      <rect x="-30" y="35" width="60" height="61" rx="19" fill="#4a2d1d" stroke="#d19a53" stroke-width="3"/>
      <ellipse cx="0" cy="64" rx="22" ry="30" fill="#ffc86e" opacity=".9"/>
      <path d="M0 80 C-13 64 2 47 4 34 C18 57 18 72 0 80Z" fill="#fff0b4"/>
      <path d="M-30 27 Q0-17 30 27 M-25 23 Q0-7 25 23" fill="none" stroke="#e7b361" stroke-width="4"/>
      <path d="M-49 104 H49 M-34 111 H34" stroke="#e5ad5d" stroke-width="4"/>
    </g>
    <g fill="none" stroke="#f5c985" stroke-opacity=".23" stroke-width="1">
      <path d="M16 47 Q82 18 154 41T289 27"/><path d="M22 58 Q90 28 159 53T286 40"/><path d="M435 29 Q570 10 700 39"/>
    </g>`, "A marked coat beneath a lantern");

  const dog = frame(`
    <rect width="720" height="380" fill="url(#paper)"/>
    <path d="M0 0H720V91Q594 121 470 100T233 103T0 88Z" fill="#0a0d12"/>
    <circle cx="594" cy="62" r="37" fill="#f0d295" opacity=".94"/><circle cx="594" cy="62" r="50" fill="none" stroke="#e2b364" stroke-opacity=".22" stroke-width="8"/>
    <path d="M542 44q20-17 34 1t32-5 27 8 42 1" fill="none" stroke="#767080" stroke-width="4" opacity=".36"/>
    <g fill="#eac47b" opacity=".7"><circle cx="74" cy="47" r="2"/><circle cx="132" cy="77" r="1.5"/><circle cx="222" cy="34" r="2"/><circle cx="370" cy="58" r="1.4"/><circle cx="468" cy="29" r="1.5"/><circle cx="677" cy="105" r="1.5"/></g>
    <path d="M45 102H675M45 104V277M675 104V277" stroke="#7e4f2e" stroke-width="8" opacity=".7"/>
    <path d="M74 105V277M191 105V277M309 105V277M427 105V277M545 105V277" stroke="#2b2020" stroke-width="16"/>
    <path d="M0 278 Q170 250 350 278T720 265V380H0Z" fill="url(#wood)"/>
    <path d="M0 309 Q184 283 352 312T720 300M0 342Q185 318 372 345t348-8" fill="none" stroke="#a06737" stroke-width="3" opacity=".35"/>
    <g transform="translate(344 210)">
      <path d="M-157 72 Q-154 27 -112 10 Q-73-11 -18 2 Q38 16 87 2 Q122-7 152 17 Q171 34 160 59 Q149 88 99 93 L-102 95 Q-149 93-157 72Z" fill="#111419" stroke="#b17b40" stroke-width="3"/>
      <path d="M-78 16 Q-106-28 -77-46 Q-53-59 -32-35 Q-17-19 -25 11" fill="#17191d" stroke="#b17b40" stroke-width="3"/>
      <path d="M-76-41 L-93-73 Q-76-88 -60-66 L-45-47Z" fill="#111419" stroke="#b17b40" stroke-width="3"/>
      <path d="M-30-29 Q-7-42 16-26" fill="none" stroke="#d2a05a" stroke-width="3"/>
      <path d="M-50-38 L-42-39 M-77-39 L-69-42" stroke="#f5c778" stroke-width="3"/>
      <path d="M-112 76 Q-69 47 -28 72M12 74 Q68 47 117 70" fill="none" stroke="#d09a52" stroke-width="3" opacity=".6"/>
      <path d="M-159 57 Q-190 36 -179 10 Q-170-6 -151 6" fill="none" stroke="#aa7540" stroke-width="6"/>
      <path d="M-109 92v28M-62 92v33M75 91v31M123 90v27" stroke="#15171b" stroke-width="18"/>
    </g>
    <g transform="translate(75 142)">
      <path d="M-4 95 V17 H83 V95" fill="#211719" stroke="#ac7540" stroke-width="3"/>
      <path d="M-20 17 H99M-10 6 H90" stroke="#b47d42" stroke-width="5"/>
      <path d="M-2 96H80" stroke="#e4ad5e" stroke-width="4"/>
      <path d="M24 17L38 74M51 17L62 74" stroke="#8e582f" stroke-width="2"/>
      <path d="M33 79 Q40 68 47 79" fill="none" stroke="#f2be6a" stroke-width="3"/>
    </g>
    <path d="M100 258l18-17 18 17-18 17ZM205 274l20-18 15 19-18 18ZM568 253l17-17 18 17-18 19ZM623 288l20-15 14 17-19 16Z" fill="#b9773d" opacity=".65"/>
    <path d="M22 349 Q160 325 290 346T520 339T698 348" fill="none" stroke="#e2a55b" stroke-width="2" opacity=".35"/>`, "A sleeping dog in a moonlit stable");

  const bird = frame(`
    <rect width="720" height="380" fill="url(#paper)"/>
    <path d="M0 0H720V119Q601 101 472 131T238 110T0 130Z" fill="#11151b"/>
    <path d="M0 128 Q142 107 291 129T519 119T720 133V249Q548 231 404 249T146 242T0 260Z" fill="#26353a" opacity=".78"/>
    <path d="M0 224 Q130 195 267 221T511 210T720 226V380H0Z" fill="#0b1315"/>
    <path d="M0 273 Q174 239 337 272T720 265" fill="none" stroke="#8a643c" stroke-width="6" opacity=".58"/>
    <path d="M0 307 Q198 278 354 310T720 298 M0 338Q174 309 352 340t368-9" fill="none" stroke="#d09a54" stroke-width="2" opacity=".34"/>
    <g fill="none" stroke="#c49350" stroke-width="5" opacity=".75">
      <path d="M40 330V217M72 330V245M104 330V198M630 330V222M666 330V251M698 330V208"/>
      <path d="M24 239q22-20 38 0t35 0 34 6M612 244q22-21 38 0t34-1 30 4"/>
    </g>
    <ellipse cx="394" cy="264" rx="115" ry="17" fill="#070a0b" opacity=".8"/>
    <g transform="translate(394 202)" filter="url(#grain)">
      <path d="M-61 13 Q-46-59 5-88 Q50-103 77-59 Q90-36 77-6 Q58 22 24 35 L-27 46 Q-53 44-61 13Z" fill="#e2b765" stroke="#f3ce81" stroke-width="3"/>
      <path d="M-32-29 Q-2-4 44 6 Q76 13 105 0 Q86 41 42 51 L-26 43Z" fill="#ae7438" stroke="#f1c979" stroke-width="3"/>
      <path d="M74-6 L126 12 L82 28" fill="#c18c46" stroke="#f4ca79" stroke-width="3"/>
      <path d="M-11 30 Q-39 61-57 116 M23 33 Q7 73 9 122" fill="none" stroke="#d5a152" stroke-width="6"/>
      <path d="M-51-62 Q-89-116-107-130 Q-62-125-29-91 Q-9-68 10-36" fill="#b27a3e" stroke="#ebbd6d" stroke-width="3"/>
      <path d="M-75-100L-34-73M-87-113L-42-80M-97-122L-48-86" stroke="#f6d487" stroke-width="2" opacity=".7"/>
      <circle cx="39" cy="-50" r="5" fill="#19171a"/><circle cx="40" cy="-51" r="2" fill="#f5d07c"/>
      <path d="M-53-4 Q-9 8 9 40" fill="none" stroke="#f7d88a" stroke-width="3" opacity=".72"/>
    </g>
    <path d="M266 214 Q296 194 328 210 M488 191q29-20 59-4" fill="none" stroke="#e4bb72" stroke-width="3" opacity=".6"/>
    <g fill="#d59f56" opacity=".8"><circle cx="109" cy="116" r="2"/><circle cx="159" cy="155" r="1.5"/><circle cx="262" cy="85" r="2"/><circle cx="503" cy="71" r="2"/><circle cx="653" cy="127" r="1.6"/></g>`, "A pelican over dark water");

  const ward = frame(`
    <rect width="720" height="380" fill="url(#paper)"/>
    <path d="M0 0H720V380H0Z" fill="#17191c"/>
    <path d="M0 23H720M0 81H720" stroke="#6e4b32" stroke-width="4" opacity=".5"/>
    <g opacity=".72">
      <path d="M34 30H170V143H34Z" fill="#2b3031" stroke="#bb874a" stroke-width="3"/>
      <path d="M51 42H153V132H51Z" fill="#152229"/>
      <path d="M51 87H153M102 42V132" stroke="#d49e59" stroke-width="3" opacity=".7"/>
      <path d="M187 30H323V143H187Z" fill="#292e2f" stroke="#bb874a" stroke-width="3"/>
      <path d="M204 42H306V132H204Z" fill="#152229"/>
      <path d="M204 87H306M255 42V132" stroke="#d49e59" stroke-width="3" opacity=".7"/>
      <path d="M340 30H476V143H340Z" fill="#292e2f" stroke="#bb874a" stroke-width="3"/>
      <path d="M357 42H459V132H357Z" fill="#152229"/>
      <path d="M357 87H459M408 42V132" stroke="#d49e59" stroke-width="3" opacity=".7"/>
      <path d="M493 30H629V143H493Z" fill="#292e2f" stroke="#bb874a" stroke-width="3"/>
      <path d="M510 42H612V132H510Z" fill="#152229"/>
      <path d="M510 87H612M561 42V132" stroke="#d49e59" stroke-width="3" opacity=".7"/>
    </g>
    <path d="M0 149 Q172 124 344 151T720 143V380H0Z" fill="url(#wood)"/>
    <path d="M0 182H720M0 267H720M0 351H720" stroke="#875331" stroke-width="4" opacity=".3"/>
    <g transform="translate(367 116)">
      <ellipse cx="0" cy="209" rx="288" ry="14" fill="#07090b" opacity=".72"/>
      <g transform="translate(-228 37)">
        <path d="M0 51H145V157H0Z" fill="#c59d6c" stroke="#e1bb7a" stroke-width="3"/><path d="M-23 48H161" stroke="#f0cb86" stroke-width="7"/><path d="M14 83H130M14 118H130" stroke="#b6804b" stroke-width="3" opacity=".55"/>
        <path d="M29 51 Q66 21 103 51" fill="#28252a" stroke="#d5ae72" stroke-width="3"/><circle cx="66" cy="38" r="13" fill="#181a1e"/>
      </g>
      <g transform="translate(-67 23)">
        <path d="M0 51H145V171H0Z" fill="#c59d6c" stroke="#e1bb7a" stroke-width="3"/><path d="M-23 48H161" stroke="#f0cb86" stroke-width="7"/><path d="M14 88H130M14 132H130" stroke="#b6804b" stroke-width="3" opacity=".55"/>
        <path d="M29 51 Q66 21 103 51" fill="#28252a" stroke="#d5ae72" stroke-width="3"/><circle cx="67" cy="37" r="13" fill="#181a1e"/>
      </g>
      <g transform="translate(95 42)">
        <path d="M0 51H145V158H0Z" fill="#c59d6c" stroke="#e1bb7a" stroke-width="3"/><path d="M-23 48H161" stroke="#f0cb86" stroke-width="7"/><path d="M14 84H130M14 121H130" stroke="#b6804b" stroke-width="3" opacity=".55"/>
        <path d="M29 51 Q66 21 103 51" fill="#28252a" stroke="#d5ae72" stroke-width="3"/><circle cx="67" cy="37" r="13" fill="#181a1e"/>
      </g>
    </g>
    <g transform="translate(70 155)">
      <ellipse cx="0" cy="165" rx="55" ry="11" fill="#08090b" opacity=".75"/>
      <path d="M-42 151V46Q-40 28-24 21H24Q40 28 42 46V151Z" fill="url(#brass)" stroke="#e4af62" stroke-width="3"/>
      <rect x="-31" y="52" width="62" height="83" rx="20" fill="#40291c" stroke="#d89d50" stroke-width="3"/>
      <ellipse cx="0" cy="92" rx="23" ry="34" fill="#ffc66e" opacity=".94"/><path d="M0 114C-13 95 4 77 4 63Q20 92 0 114Z" fill="#fff0b4"/>
      <path d="M-33 30Q0-16 33 30M-27 27Q0 0 27 27" fill="none" stroke="#efb969" stroke-width="4"/>
    </g>
    <path d="M0 357 Q171 334 344 354T720 346" fill="none" stroke="#dda25a" stroke-width="2" opacity=".45"/>`, "A quiet hospital ward");

  const scenes = Object.freeze({ coat, dog, bird, ward });
  root.trailArt = function trailArt(id) {
    return scenes[id] || scenes.coat;
  };
})(typeof window === "undefined" ? globalThis : window);
