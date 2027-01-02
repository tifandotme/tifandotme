#!/usr/bin/env python3
"""Writes README.md and images/ from public GitHub data. Standard library only.

Run it with: GITHUB_TOKEN=$(gh auth token) python3 update.py
"""

import datetime
import json
import os
import pathlib
import re
import urllib.request

USER = "tifandotme"
RECENT_LINES = 4
# Public repos that never get a line in the recent work list. Their stars still count.
NEVER_SHOW = {USER, "renovate-branch-limit"}

ROOT = pathlib.Path(__file__).parent
# Text, soft text and hairline colours, from tifan.me
COLORS = {"light": ("#171717", "#5c5c5c", "#d4d4d4"), "dark": ("#eeeeee", "#b5b5b5", "#313131")}
# Outlines (width, path) at 1000 units per em, because GitHub blocks fonts in images.
# HEAD is Instrument Sans SemiBold, BODY is Nunito Sans. BODY holds only the letters the images use.
HEAD = {
    ",": (275, "M67 -160V-98Q108 -85 121.5 -59.0Q135 -33 135 12L186 0H66V144H209V39Q209 -35 176.5 -87.0Q144 -139 67 -160Z"),
    "0": (677, "M338 -10Q250 -10 182.0 37.5Q114 85 75.5 169.5Q37 254 37 363Q37 472 75.0 554.5Q113 637 181.5 683.5Q250 730 338 730Q427 730 495.0 683.5Q563 637 601.5 554.5Q640 472 640 363Q640 253 601.5 169.0Q563 85 495.0 37.5Q427 -10 338 -10ZM338 99Q393 99 429.0 134.0Q465 169 483.5 229.0Q502 289 502 364Q502 439 484.0 497.0Q466 555 429.5 588.0Q393 621 338 621Q284 621 247.5 587.5Q211 554 193.0 496.0Q175 438 175 364Q175 288 193.0 228.0Q211 168 248.0 133.5Q285 99 338 99Z"),
    "1": (387, "M198 0V605L217 593Q203 563 173.0 536.5Q143 510 103.0 491.0Q63 472 17 464V589Q57 595 98.0 615.0Q139 635 172.0 662.5Q205 690 219 720H325V0Z"),
    "2": (557, "M30 0V103Q132 187 200.5 248.5Q269 310 310.0 357.0Q351 404 368.5 443.5Q386 483 386 521Q386 571 358.0 599.0Q330 627 280 627Q228 627 195.0 596.5Q162 566 155 511H23Q34 612 104.0 671.0Q174 730 286 730Q397 730 460.5 672.5Q524 615 524 513Q524 462 506.5 414.5Q489 367 448.5 315.5Q408 264 340.5 202.5Q273 141 172 63L141 103H537V0Z"),
    "3": (579, "M297 -10Q223 -10 164.5 17.0Q106 44 69.5 97.0Q33 150 27 225H157Q166 159 201.0 126.0Q236 93 294 93Q346 93 378.5 122.0Q411 151 411 205Q411 259 379.5 292.0Q348 325 281 325H208V426H278Q337 426 365.5 454.5Q394 483 394 528Q394 573 368.5 600.0Q343 627 291 627Q243 627 208.5 598.5Q174 570 167 514H35Q43 581 76.5 629.0Q110 677 166.0 703.5Q222 730 295 730Q367 730 420.0 706.5Q473 683 502.5 640.5Q532 598 532 539Q532 488 509.0 450.0Q486 412 449.5 390.5Q413 369 373 369L370 390Q426 390 466.0 364.5Q506 339 527.5 296.0Q549 253 549 199Q549 136 516.5 88.5Q484 41 427.0 15.5Q370 -10 297 -10Z"),
    "4": (615, "M380 0V190L386 210V621L436 599L140 202L83 249H591V146H27V245L384 720H513V0Z"),
    "5": (581, "M293 -10Q184 -10 115.0 47.0Q46 104 30 204H162Q171 151 206.5 122.0Q242 93 290 93Q343 93 376.5 128.0Q410 163 410 236Q410 307 377.5 343.5Q345 380 291 380Q256 380 228.0 365.0Q200 350 186 323H68L103 720H506V617H156L220 635L200 388L160 395Q184 432 222.0 454.0Q260 476 318 476Q387 476 438.5 446.0Q490 416 519.5 362.5Q549 309 549 234Q549 157 517.0 102.5Q485 48 428.0 19.0Q371 -10 293 -10Z"),
    "6": (615, "M323 -10Q186 -10 111.5 82.5Q37 175 37 346Q37 466 72.5 552.0Q108 638 174.5 684.0Q241 730 331 730Q432 730 496.0 675.5Q560 621 575 524H443Q437 574 406.5 600.5Q376 627 330 627Q252 627 212.5 560.0Q173 493 173 354V289L145 298Q155 346 184.0 381.0Q213 416 257.0 435.0Q301 454 354 454Q423 454 475.0 425.0Q527 396 556.5 344.5Q586 293 586 223Q586 153 553.0 100.5Q520 48 461.0 19.0Q402 -10 323 -10ZM316 93Q373 93 410.0 127.0Q447 161 447 223Q447 286 410.0 319.5Q373 353 314 353Q256 353 216.5 320.5Q177 288 177 227Q177 186 196.0 155.5Q215 125 246.5 109.0Q278 93 316 93Z"),
    "7": (561, "M154 0Q169 171 237.0 332.0Q305 493 420 640L422 617H24V720H540V627Q468 523 416.5 421.5Q365 320 334.5 216.0Q304 112 296 0Z"),
    "8": (598, "M300 -10Q220 -10 160.0 17.0Q100 44 66.5 91.5Q33 139 33 201Q33 255 57.0 298.0Q81 341 122.5 365.5Q164 390 218 390L229 369Q175 369 135.0 389.5Q95 410 74.0 447.5Q53 485 53 534Q53 593 83.5 637.0Q114 681 169.5 705.5Q225 730 299 730Q374 730 429.0 705.5Q484 681 514.5 637.0Q545 593 545 535Q545 485 524.0 447.5Q503 410 463.0 389.5Q423 369 368 369L380 390Q434 390 475.5 365.5Q517 341 541.0 298.0Q565 255 565 201Q565 139 532.0 91.0Q499 43 439.5 16.5Q380 -10 300 -10ZM299 93Q359 93 392.5 124.5Q426 156 426 211Q426 266 391.5 297.0Q357 328 299 328Q240 328 206.0 297.0Q172 266 172 211Q172 155 206.0 124.0Q240 93 299 93ZM299 423Q348 423 378.0 450.5Q408 478 408 525Q408 573 377.5 600.0Q347 627 298 627Q250 627 220.0 599.5Q190 572 190 525Q190 478 220.5 450.5Q251 423 299 423Z"),
    "9": (619, "M291 -10Q218 -10 165.0 17.0Q112 44 81.0 94.0Q50 144 41 212H173Q179 151 210.0 122.0Q241 93 295 93Q333 93 360.0 108.5Q387 124 404.0 156.5Q421 189 428.5 241.0Q436 293 436 366V431L471 429Q461 382 432.0 347.0Q403 312 359.0 292.5Q315 273 261 273Q193 273 141.5 302.0Q90 331 60.5 382.0Q31 433 31 499Q31 569 64.0 620.5Q97 672 156.0 701.0Q215 730 293 730Q432 730 505.5 637.5Q579 545 579 368Q579 249 545.5 164.5Q512 80 447.5 35.0Q383 -10 291 -10ZM302 374Q362 374 396.0 407.0Q430 440 430 495Q430 533 414.5 563.0Q399 593 370.0 610.0Q341 627 301 627Q242 627 208.0 591.5Q174 556 174 500Q174 445 207.5 409.5Q241 374 302 374Z"),
}
BODY = {
    " ": (257, ""),
    ",": (228, "M105 -114 67 -85Q85 -66 94.5 -49.5Q104 -33 107.5 -16.5Q111 0 111 17L129 0H63V102H165V30Q165 3 159.5 -21.5Q154 -46 141.0 -69.0Q128 -92 105 -114Z"),
    "1": (600, "M124 0V70H285V634H328L158 526L123 587L308 705H367V70H518V0Z"),
    "2": (600, "M90 0V62L331 322Q365 359 386.0 391.5Q407 424 417.0 455.0Q427 486 427 518Q427 578 390.5 609.5Q354 641 284 641Q230 641 183.5 621.5Q137 602 95 561L64 625Q103 665 163.5 689.5Q224 714 291 714Q362 714 411.0 692.0Q460 670 485.0 627.5Q510 585 510 524Q510 492 502.5 461.5Q495 431 479.5 400.5Q464 370 440.5 338.0Q417 306 384 272L172 47V70H539V0Z"),
    "A": (729, "M19 0 330 705H400L711 0H626L539 201L579 180H149L190 201L104 0ZM364 609 203 230 179 249H549L527 230L366 609Z"),
    "D": (742, "M87 0V705H325Q440 705 519.5 664.5Q599 624 640.5 545.5Q682 467 682 353Q682 239 640.5 160.0Q599 81 519.5 40.5Q440 0 325 0ZM169 70H319Q458 70 526.5 141.0Q595 212 595 353Q595 494 526.0 564.5Q457 635 319 635H169Z"),
    "F": (548, "M87 0V705H523V636H169V390H503V321H169V0Z"),
    "J": (324, "M-4 -7 -10 62 50 66Q85 69 108.0 83.5Q131 98 143.0 125.0Q155 152 155 188V705H237V187Q237 130 217.0 88.5Q197 47 158.0 24.0Q119 1 61 -3Z"),
    "M": (855, "M89 0V705H158L444 168H414L698 705H767V0H691V595H715L456 109H402L140 596H164V0Z"),
    "N": (740, "M87 0V705H151L600 106H576V705H652V0H590L141 599H164V0Z"),
    "O": (767, "M383 -9Q310 -9 250.0 16.5Q190 42 148.0 89.0Q106 136 83.5 203.0Q61 270 61 353Q61 437 83.5 503.5Q106 570 148.0 616.5Q190 663 249.5 688.5Q309 714 383 714Q458 714 517.5 689.0Q577 664 619.5 617.0Q662 570 684.5 503.5Q707 437 707 354Q707 270 684.0 203.0Q661 136 619.0 89.0Q577 42 517.5 16.5Q458 -9 383 -9ZM383 64Q459 64 511.5 98.0Q564 132 592.0 197.0Q620 262 620 353Q620 445 592.0 509.0Q564 573 511.5 607.0Q459 641 383 641Q309 641 256.5 607.0Q204 573 176.0 508.5Q148 444 148 353Q148 262 176.0 197.5Q204 133 256.5 98.5Q309 64 383 64Z"),
    "S": (615, "M315 -9Q260 -9 211.5 1.0Q163 11 122.5 29.5Q82 48 49 75L78 141Q112 116 147.5 98.5Q183 81 224.5 72.5Q266 64 315 64Q405 64 448.5 97.5Q492 131 492 186Q492 215 478.5 236.0Q465 257 434.5 272.0Q404 287 355 297L251 318Q157 338 110.5 383.5Q64 429 64 505Q64 568 96.5 615.0Q129 662 187.5 688.0Q246 714 321 714Q369 714 412.0 704.0Q455 694 491.5 674.5Q528 655 556 627L527 563Q482 604 432.0 622.5Q382 641 320 641Q267 641 228.5 625.0Q190 609 168.5 578.5Q147 548 147 508Q147 460 176.5 432.0Q206 404 273 391L377 369Q478 348 526.5 305.5Q575 263 575 190Q575 132 543.5 86.5Q512 41 453.5 16.0Q395 -9 315 -9Z"),
    "a": (530, "M229 -9Q179 -9 139.5 10.5Q100 30 77.0 64.0Q54 98 54 140Q54 194 81.5 225.0Q109 256 172.5 269.0Q236 282 346 282H391V229H347Q286 229 245.0 225.0Q204 221 180.0 211.0Q156 201 146.0 185.0Q136 169 136 145Q136 104 164.5 78.0Q193 52 242 52Q282 52 312.5 71.0Q343 90 360.5 123.0Q378 156 378 199V313Q378 375 353.0 402.5Q328 430 271 430Q227 430 186.0 417.5Q145 405 102 377L74 436Q100 454 133.0 467.5Q166 481 202.0 488.0Q238 495 271 495Q334 495 375.0 474.5Q416 454 436.0 412.5Q456 371 456 306V0H380V113H389Q381 75 358.5 48.0Q336 21 303.0 6.0Q270 -9 229 -9Z"),
    "b": (583, "M322 -9Q256 -9 208.5 25.0Q161 59 145 116H155V0H76V705H157V373H145Q162 429 209.0 462.0Q256 495 322 495Q388 495 436.0 464.5Q484 434 510.5 377.5Q537 321 537 243Q537 166 510.5 109.5Q484 53 435.5 22.0Q387 -9 322 -9ZM305 56Q374 56 414.5 104.5Q455 153 455 243Q455 334 414.5 382.0Q374 430 305 430Q237 430 196.0 382.0Q155 334 155 243Q155 153 196.0 104.5Q237 56 305 56Z"),
    "c": (463, "M282 -9Q209 -9 156.0 23.0Q103 55 74.5 112.5Q46 170 46 246Q46 323 74.5 379.0Q103 435 156.0 465.0Q209 495 282 495Q327 495 371.0 479.0Q415 463 444 434L416 375Q387 403 352.5 416.0Q318 429 287 429Q211 429 170.0 381.5Q129 334 129 245Q129 158 170.0 107.5Q211 57 287 57Q318 57 352.5 70.0Q387 83 416 112L444 53Q415 24 370.5 7.5Q326 -9 282 -9Z"),
    "d": (583, "M261 -9Q196 -9 147.5 22.0Q99 53 72.5 109.5Q46 166 46 243Q46 321 72.5 377.5Q99 434 147.5 464.5Q196 495 261 495Q327 495 374.0 462.0Q421 429 437 373H426V705H507V0H428V116H438Q422 59 374.5 25.0Q327 -9 261 -9ZM278 56Q347 56 387.5 104.5Q428 153 428 243Q428 334 387.5 382.0Q347 430 278 430Q210 430 169.0 382.0Q128 334 128 243Q128 153 169.0 104.5Q210 56 278 56Z"),
    "e": (532, "M295 -9Q218 -9 162.5 21.5Q107 52 76.5 108.0Q46 164 46 242Q46 318 76.0 374.5Q106 431 158.5 463.0Q211 495 280 495Q346 495 393.0 466.0Q440 437 465.5 384.0Q491 331 491 257V226H108V279H437L421 266Q421 346 385.5 390.5Q350 435 282 435Q231 435 195.5 411.5Q160 388 142.0 346.5Q124 305 124 250V244Q124 183 143.5 141.0Q163 99 202.0 77.5Q241 56 295 56Q338 56 378.5 69.5Q419 83 455 114L483 57Q450 27 399.0 9.0Q348 -9 295 -9Z"),
    "g": (586, "M291 -189Q228 -189 172.5 -172.5Q117 -156 74 -123L101 -64Q131 -85 160.5 -98.5Q190 -112 221.5 -118.0Q253 -124 287 -124Q358 -124 394.5 -86.0Q431 -48 431 24V137H441Q426 79 377.5 45.0Q329 11 264 11Q197 11 148.0 41.5Q99 72 72.5 127.0Q46 182 46 254Q46 326 72.5 380.5Q99 435 148.0 465.0Q197 495 264 495Q330 495 378.0 461.5Q426 428 440 371H431V486H510V35Q510 -39 485.5 -89.0Q461 -139 412.0 -164.0Q363 -189 291 -189ZM279 77Q349 77 390.0 125.0Q431 173 431 254Q431 335 390.0 382.5Q349 430 279 430Q210 430 169.0 382.5Q128 335 128 254Q128 173 169.0 125.0Q210 77 279 77Z"),
    "h": (568, "M76 0V705H157V378H144Q165 436 212.5 465.5Q260 495 322 495Q380 495 418.5 474.0Q457 453 476.0 410.5Q495 368 495 303V0H414V298Q414 343 402.5 372.0Q391 401 366.5 415.0Q342 429 303 429Q259 429 226.0 410.0Q193 391 175.0 357.0Q157 323 157 277V0Z"),
    "i": (232, "M66 607V698H166V607ZM76 0V486H157V0Z"),
    "l": (296, "M225 -9Q151 -9 113.5 35.0Q76 79 76 161V705H157V167Q157 132 166.5 108.0Q176 84 195.0 72.0Q214 60 242 60Q254 60 265.5 61.5Q277 63 287 66L285 -2Q269 -5 254.5 -7.0Q240 -9 225 -9Z"),
    "m": (856, "M78 0V486H157V378H146Q158 415 181.5 441.5Q205 468 237.5 481.5Q270 495 309 495Q371 495 409.5 465.5Q448 436 461 374H446Q464 430 510.5 462.5Q557 495 619 495Q674 495 709.5 474.0Q745 453 763.0 410.5Q781 368 781 303V0H700V299Q700 366 677.0 397.5Q654 429 599 429Q560 429 530.5 410.0Q501 391 485.5 356.5Q470 322 470 275V0H389V299Q389 366 365.5 397.5Q342 429 288 429Q248 429 219.0 410.0Q190 391 174.5 356.5Q159 322 159 275V0Z"),
    "n": (568, "M76 0V486H155V378H144Q165 436 212.5 465.5Q260 495 322 495Q380 495 418.5 474.0Q457 453 476.0 410.5Q495 368 495 303V0H414V298Q414 343 402.5 372.0Q391 401 366.5 415.0Q342 429 303 429Q259 429 226.0 410.0Q193 391 175.0 357.0Q157 323 157 277V0Z"),
    "o": (556, "M278 -9Q207 -9 155.0 22.0Q103 53 74.5 109.5Q46 166 46 243Q46 320 74.5 376.5Q103 433 155.0 464.0Q207 495 278 495Q349 495 401.0 464.0Q453 433 481.5 376.5Q510 320 510 243Q510 166 481.5 109.5Q453 53 401.0 22.0Q349 -9 278 -9ZM278 56Q347 56 387.5 104.5Q428 153 428 244Q428 334 387.5 382.0Q347 430 278 430Q210 430 169.0 382.0Q128 334 128 244Q128 153 169.0 104.5Q210 56 278 56Z"),
    "p": (583, "M76 -180V486H155V371H145Q161 428 208.5 461.5Q256 495 322 495Q387 495 435.5 464.5Q484 434 510.5 377.5Q537 321 537 243Q537 166 510.5 109.5Q484 53 436.0 22.0Q388 -9 322 -9Q256 -9 209.0 24.5Q162 58 145 114H157V-180ZM305 56Q374 56 414.5 104.5Q455 153 455 243Q455 334 414.5 382.0Q374 430 305 430Q237 430 196.0 382.0Q155 334 155 243Q155 153 196.0 104.5Q237 56 305 56Z"),
    "q": (583, "M426 -180V114H437Q421 58 374.0 24.5Q327 -9 261 -9Q196 -9 147.5 22.0Q99 53 72.5 109.5Q46 166 46 243Q46 321 72.5 377.5Q99 434 147.5 464.5Q196 495 261 495Q327 495 374.5 461.5Q422 428 438 371H428V486H507V-180ZM278 56Q347 56 387.5 104.5Q428 153 428 243Q428 334 387.5 382.0Q347 430 278 430Q210 430 169.0 382.0Q128 334 128 243Q128 153 169.0 104.5Q210 56 278 56Z"),
    "r": (358, "M76 0V486H155V371H145Q162 430 204.0 460.5Q246 491 315 496L344 499L350 429L299 423Q231 417 194.5 379.5Q158 342 158 277V0Z"),
    "s": (481, "M240 -9Q202 -9 166.5 -1.5Q131 6 100.5 19.5Q70 33 48 52L74 109Q98 90 126.0 77.5Q154 65 183.0 59.0Q212 53 242 53Q299 53 328.0 74.0Q357 95 357 131Q357 159 338.0 175.5Q319 192 278 201L187 221Q124 234 93.5 266.0Q63 298 63 349Q63 394 86.5 426.5Q110 459 153.0 477.0Q196 495 253 495Q287 495 318.0 488.0Q349 481 376.5 467.5Q404 454 424 434L397 377Q378 395 354.0 407.5Q330 420 304.5 426.5Q279 433 253 433Q197 433 168.0 411.0Q139 389 139 353Q139 325 157.0 307.0Q175 289 213 281L304 262Q369 248 401.5 217.5Q434 187 434 135Q434 91 410.0 58.5Q386 26 342.5 8.5Q299 -9 240 -9Z"),
    "t": (350, "M271 -9Q185 -9 142.0 37.0Q99 83 99 168V423H4V486H99V635H180V486H334V423H180V176Q180 119 204.0 89.5Q228 60 282 60Q298 60 314.0 64.0Q330 68 343 72L357 10Q344 3 319.0 -3.0Q294 -9 271 -9Z"),
    "u": (561, "M248 -9Q189 -9 150.5 12.5Q112 34 92.5 77.0Q73 120 73 184V486H154V185Q154 142 165.5 113.5Q177 85 201.5 71.5Q226 58 264 58Q306 58 337.0 77.0Q368 96 386.0 130.0Q404 164 404 210V486H485V0H406V112H419Q399 53 353.5 22.0Q308 -9 248 -9Z"),
    "v": (515, "M219 0 10 486H98L272 60H245L422 486H505L295 0Z"),
    "y": (514, "M132 -180 223 25V-10L10 486H98L272 60H245L421 486H506L217 -180Z"),
}

# isFork, isArchived and privacy are filtered here, so a repo that goes private drops out.
QUERY = """
query($user: String!) {
  user(login: $user) {
    id
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      pageInfo { hasNextPage }
      nodes {
        name
        stargazerCount
      }
    }
  }
  prs: search(type: ISSUE, query: "author:USER is:pr is:public") { issueCount }
  merged: search(type: ISSUE, query: "author:USER is:pr is:merged is:public") { issueCount }
  issues: search(type: ISSUE, query: "author:USER is:issue is:public") { issueCount }
  elsewhere: search(type: ISSUE, first: 1, query: "author:USER -user:USER is:public sort:created-desc") {
    nodes {
      ... on Issue { __typename url createdAt repository { nameWithOwner } }
      ... on PullRequest { __typename url createdAt repository { nameWithOwner } }
    }
  }
}
""".replace("USER", USER)

# shortcut: a feature or fix older than your last 100 commits in a repo is missed, page the history then
COMMITS = """
query($user: String!, $id: ID!) {
  user(login: $user) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, isArchived: false, privacy: PUBLIC) {
      nodes {
        name
        description
        defaultBranchRef {
          target { ... on Commit { history(first: 100, author: {id: $id}) { nodes { messageHeadline url authoredDate } } } }
        }
      }
    }
  }
}
"""


def fetch(url, body=None):
    headers = {"User-Agent": USER}
    if body:
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
        body = json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=30) as response:
        return response.read().decode()


def graphql(query, **variables):
    result = json.loads(fetch("https://api.github.com/graphql", {"query": query, "variables": variables}))
    if "errors" in result:
        raise RuntimeError(result["errors"])
    return result["data"]


def parse_total(html):
    """Returns the last 12 months' total from the public contribution graph."""
    # GitHub can change this page at any time. Stop then, so the last good README stays up.
    match = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    if not match:
        raise RuntimeError("No 12-month total on the contributions page")
    return int(match[1].replace(",", ""))


def weekly(html, total):
    """Returns 52 (days, contributions) blocks of 7 days, ending on the newest day."""
    # Calendar weeks would end every Sunday on an almost empty week, and the line would drop.
    ids = re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)"', html)
    tips = dict(re.findall(r'for="(contribution-day-component-[\d-]+)"[^>]*>([\d,]+|No) contributions?', html))
    days = sorted((datetime.date.fromisoformat(date), int(tips[key].replace(",", "").replace("No", "0"))) for date, key in ids)
    if len(days) < 364 or sum(count for _, count in days) != total:
        raise RuntimeError("The contribution graph's days don't add up to its total")
    blocks = [days[i : i + 7] for i in range(len(days) - 364, len(days), 7)]
    return [([day for day, _ in block], sum(count for _, count in block)) for block in blocks]


def text(value, x, y, size, fill, font=BODY, track=0):
    scale, paths = size / 1000, []
    for char in value:
        advance, path = font[char]
        if path:
            paths.append(f'<path transform="translate({x:.1f} {y:.1f}) scale({scale:.4f} -{scale:.4f})" d="{path}"/>')
        x += advance * scale + track * size
    return f'<g fill="{fill}">{"".join(paths)}</g>'


def thread(weeks, width, top, bottom, stroke, month_step, ink, soft):
    """The year as one line that draws itself once, with a few month names under it."""
    peak = max(count for _, count in weeks) or 1
    step = (width - 8) / (len(weeks) - 1)
    points = [(4 + i * step, bottom - count / peak * (bottom - top)) for i, (_, count) in enumerate(weeks)]
    # Flat at every point, so the curve never dips below zero or rises above a peak.
    path = f"M{points[0][0]:.1f} {points[0][1]:.1f}" + "".join(
        f"C{(a + c) / 2:.1f} {b:.1f} {(a + c) / 2:.1f} {d:.1f} {c:.1f} {d:.1f}" for (a, b), (c, d) in zip(points, points[1:])
    )
    starts = [(x, day) for (x, _), (days, _) in zip(points, weeks) for day in days if day.day == 1]
    months = "".join(text(f"{day:%b}", x, bottom + 24, 13, soft) for x, day in starts[::month_step] if x < width - 30)
    return (
        "<style>.t{stroke-dasharray:1 1;animation:d 2.4s cubic-bezier(.45,0,.2,1) both}@keyframes d{from{stroke-dashoffset:1}}"
        "@media (prefers-reduced-motion:reduce){.t{animation:none}}</style>"
        f'<path class="t" pathLength="1" d="{path}" fill="none" stroke="{ink}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>{months}'
    )


def card(total, weeks, stats, phone):
    """Draws the total and the year's line, with the all-time numbers beside it, or below it on a phone."""

    def draw(ink, soft, line):
        big = 56 if phone else 72
        head = text(f"{total:,}", 0, big * 0.74 + 2, big, ink, HEAD, -0.03) + text("contributions in the last 12 months", 0, big + 18, 15, soft)
        if phone:
            body = thread(weeks, 324, 104, 180, 2, 3, ink, soft) + f'<path d="M0 226.5H324" stroke="{line}"/>'
            left, top, size, columns = 0, 256, 36, 2
        else:
            body = thread(weeks, 620, 120, 286, 2.6, 2, ink, soft) + f'<path d="M656.5 0V316" stroke="{line}"/>'
            left, top, size, columns = 688, 16, 38, 1
        body += text("All time, public repos", left, top, 15, soft)
        first = top + (42 if phone else 48)
        for i, (count, label) in enumerate(stats):
            x, y = left + i % columns * 166, first + i // columns * 76
            body += text(f"{count:,}", x, y, size, ink, HEAD, -0.02) + text(label, x, y + 24, 15, soft)
        return head + body

    return draw


def picture(title, layouts):
    """Writes each layout in light and dark and returns the HTML that picks one."""
    for name, width, height, draw in layouts:
        for theme, colors in COLORS.items():
            (ROOT / f"images/{name}-{theme}.svg").write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">'
                f"<title>{title}</title>{draw(*colors)}</svg>\n"
            )
    # For a fixed GitHub theme, GitHub replaces the whole media query of any source that has
    # "prefers-color-scheme: dark" in it, width included. No space after the colon stops that for phones.
    # shortcut: phones follow the device's theme, not GitHub's setting, until GitHub can combine both.
    return (
        "<picture>"
        '<source media="(max-width: 600px) and (prefers-color-scheme:dark)" srcset="./images/contributions-phone-dark.svg">'
        '<source media="(max-width: 600px)" srcset="./images/contributions-phone-light.svg">'
        '<source media="(prefers-color-scheme: dark)" srcset="./images/contributions-dark.svg">'
        f'<img src="./images/contributions-light.svg" alt="{title}" width="100%"></picture>'
    )


def about(description):
    """Fits a repo description into the middle of a line, with Markdown escaped."""
    text = re.sub(r"^(My|An?|The)\b", lambda word: word[0].lower(), (description or "").strip().rstrip("."))
    return re.sub(r"([\\`*_\[\]<>])", r"\\\1", text)


def recent(repos, elsewhere):
    """Newest feature or fix per own repo, plus the newest thing opened in someone else's."""
    opened = {"Issue": "opened an issue", "PullRequest": "opened a PR"}
    items = [(node["createdAt"], node["url"], node["repository"]["nameWithOwner"], f", {opened[node['__typename']]},") for node in elsewhere]
    for repo in repos:
        if repo["name"] in NEVER_SHOW or not repo["defaultBranchRef"]:
            continue
        description = about(repo["description"])
        commits = [
            (commit["authoredDate"], commit["url"], repo["name"], f"{description and ', '}{description}, updated")
            for commit in repo["defaultBranchRef"]["target"]["history"]["nodes"]
            if re.match(r"(feat|fix)(\((?!deps)[^)]*\))?!?:", commit["messageHeadline"])
        ]
        items += [max(commits)] if commits else []
    lines = []
    for date, url, repo, what in sorted(items, reverse=True)[:RECENT_LINES]:
        day = datetime.date.fromisoformat(date[:10])
        lines.append(f"- **[{repo}]({url})**{what} {day.day} {day:%b}")
    return "\n".join(lines)


def main():
    page = fetch(f"https://github.com/users/{USER}/contributions")
    total = parse_total(page)
    weeks = weekly(page, total)
    data = graphql(QUERY, user=USER)
    active = graphql(COMMITS, user=USER, id=data["user"]["id"])["user"]["repositories"]["nodes"]
    if data["user"]["repositories"]["pageInfo"]["hasNextPage"]:
        raise RuntimeError("More than 100 public repos: page the query, or the totals are too low")

    stats = [
        (sum(repo["stargazerCount"] for repo in data["user"]["repositories"]["nodes"]), "stars"),
        (data["prs"]["issueCount"], "pull requests"),
        (data["merged"]["issueCount"], "merged"),
        (data["issues"]["issueCount"], "issues opened"),
    ]
    title = f"{total:,} contributions in the last 12 months. All time, public repos: " + ", ".join(f"{count:,} {label}" for count, label in stats)
    image = picture(
        title,
        [
            ("contributions", 846, 320, card(total, weeks, stats, phone=False)),
            ("contributions-phone", 324, 402, card(total, weeks, stats, phone=True)),
        ],
    )
    readme = f"""\
<!-- Written by update.py every day. Edit the text there, not here. -->

<p>{image}</p>

Recently worked on:

{recent(active, data["elsewhere"]["nodes"])}
"""
    (ROOT / "README.md").write_text(readme)


if __name__ == "__main__":
    main()
