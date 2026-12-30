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
# Public repos that never get a line in the recent work list. Their stars and code still count.
NEVER_SHOW = {USER, "renovate-branch-limit"}

ROOT = pathlib.Path(__file__).parent
# Number, label and line colours, from tifan.me
COLORS = {"light": ("#0d0d0d", "#6e6e77", "#cccccc"), "dark": ("#d9d9d9", "#888891", "#3d444d")}
# Outlines (width, path) at 1000 units per em, because GitHub blocks fonts in images.
# Digits are Instrument Serif, letters are Newsreader Italic.
GLYPHS = {
    "0": (460, "M230 -9Q172 -9 128.0 40.0Q84 89 60.0 173.0Q36 257 36 361Q36 465 60.0 548.5Q84 632 128.0 681.0Q172 730 230 730Q288 730 331.5 681.0Q375 632 399.5 548.5Q424 465 424 361Q424 257 399.5 173.0Q375 89 331.5 40.0Q288 -9 230 -9ZM230 18Q293 18 322.5 103.0Q352 188 352 361Q352 534 322.5 618.5Q293 703 230 703Q167 703 137.5 618.5Q108 534 108 361Q108 188 137.5 103.0Q167 18 230 18Z"),
    "1": (249, "M20 0Q5 0 5 11Q5 22 18 23L57 27Q78 29 85.5 37.0Q93 45 93 66V660Q93 677 83.5 682.5Q74 688 59 686L23 682Q5 681 5 695Q5 706 21 709Q74 718 99.0 726.5Q124 735 136 735Q157 735 157 713V66Q157 45 164.5 37.0Q172 29 193 27L226 23Q239 22 239 11Q239 0 224 0Z"),
    "2": (404, "M38 0Q20 0 20 13Q20 20 27 31L147 214Q222 328 255.5 410.5Q289 493 289 562Q289 624 263.5 657.0Q238 690 190 690Q142 690 103.0 656.5Q64 623 53 550Q50 534 38 534Q23 534 25 554Q32 620 59.5 658.5Q87 697 126.0 713.5Q165 730 205 730Q274 730 317.5 688.5Q361 647 361 573Q361 521 336.5 466.5Q312 412 269.5 347.5Q227 283 172 200L94 82Q88 73 93.5 66.5Q99 60 109 60H216Q254 60 279.0 68.5Q304 77 319.0 100.5Q334 124 342 168L351 215Q354 228 366 228Q380 228 378 211L366 23Q364 0 341 0Z"),
    "3": (371, "M135 -9Q83 -9 51.5 10.0Q20 29 20 60Q20 77 30.0 86.5Q40 96 56 96Q75 96 81.0 84.0Q87 72 90.0 57.0Q93 42 103.5 30.0Q114 18 141 18Q198 18 233.5 71.5Q269 125 269 212Q269 405 159 405Q119 405 91 386Q75 374 67 383Q61 393 75 407L147 475Q191 516 211.0 550.0Q231 584 231 618Q231 655 214.5 675.5Q198 696 169 696Q131 696 105.0 668.0Q79 640 71 591Q69 576 56 576Q42 576 44 594Q51 656 90.5 693.0Q130 730 188 730Q238 730 268.5 702.5Q299 675 299 629Q299 550 170 461L147 445Q143 442 144.5 438.5Q146 435 151 436Q168 441 185 441Q231 441 266.0 415.0Q301 389 321.0 342.5Q341 296 341 236Q341 188 324.0 144.0Q307 100 278.0 65.5Q249 31 212.0 11.0Q175 -9 135 -9Z"),
    "4": (393, "M170 0Q155 0 155 11Q155 22 168 23L211 29Q232 32 238.5 39.5Q245 47 245 66V196Q245 210 231 210H29Q10 210 10 227Q10 232 12.5 237.5Q15 243 19 252L259 710Q263 720 275 720H295Q313 720 304 703L64 280Q57 266 72 266H231Q245 266 245 280V476Q245 485 255 492L292 513Q299 517 304.0 514.5Q309 512 309 504V280Q309 266 323 266H367Q379 266 379 254V222Q379 210 367 210H323Q309 210 309 196V66Q309 45 315.5 38.0Q322 31 343 27L366 23Q379 20 379 11Q379 0 364 0Z"),
    "5": (382, "M132 -9Q105 -9 76.5 -1.0Q48 7 29.0 23.0Q10 39 10 62Q10 77 19.0 86.5Q28 96 43 96Q60 96 67.5 84.0Q75 72 81.0 57.0Q87 42 100.5 30.0Q114 18 143 18Q175 18 205.5 36.5Q236 55 256.5 97.0Q277 139 277 208Q277 303 232.0 354.5Q187 406 79 415Q64 417 67 431L120 707Q123 720 135 720H292Q309 720 316.5 726.5Q324 733 329.0 739.0Q334 745 342 745Q350 745 351.5 738.5Q353 732 351 724L336 672Q333 660 321 660H156Q144 660 141 647L112 494Q109 480 124 479Q203 470 252.5 434.5Q302 399 325.5 345.5Q349 292 349 229Q349 154 316.5 100.5Q284 47 234.5 19.0Q185 -9 132 -9Z"),
    "6": (404, "M206 -9Q156 -9 117.5 25.0Q79 59 57.5 120.0Q36 181 36 261Q36 343 59.5 420.5Q83 498 125.0 562.0Q167 626 222.5 670.0Q278 714 342 729Q352 731 356.5 727.0Q361 723 361 717Q361 707 350 704Q262 675 208.0 610.5Q154 546 128 442Q126 435 129.5 432.5Q133 430 139 434Q170 456 212 456Q259 456 296.0 426.5Q333 397 354.5 346.0Q376 295 376 229Q376 164 353.0 109.5Q330 55 291.5 23.0Q253 -9 206 -9ZM204 18Q255 18 279.5 68.5Q304 119 304 224Q304 331 281.0 381.0Q258 431 208 431Q102 431 102 218Q102 18 204 18Z"),
    "7": (364, "M99 0Q83 0 88 15L311 644Q316 660 300 660H78Q62 660 54.0 654.0Q46 648 41.0 641.5Q36 635 28 635Q20 635 18.5 641.5Q17 648 19 656L34 708Q37 720 49 720H346Q360 720 360 708Q360 700 352 675L138 11Q135 0 124 0Z"),
    "8": (433, "M215 -9Q157 -9 115.0 17.5Q73 44 50.5 85.5Q28 127 28 172Q28 234 63.0 282.5Q98 331 162 365Q168 368 168.0 372.5Q168 377 163 381Q107 419 80.0 467.5Q53 516 53 564Q53 614 77.5 651.0Q102 688 142.0 709.0Q182 730 229 730Q274 730 310.0 709.5Q346 689 367.0 653.5Q388 618 388 573Q388 521 356.0 476.5Q324 432 271 403Q265 400 265.0 395.5Q265 391 271 387Q344 341 374.5 292.5Q405 244 405 186Q405 130 380.0 86.0Q355 42 312.0 16.5Q269 -9 215 -9ZM226 415Q239 406 252 416Q290 443 309.5 485.0Q329 527 329 576Q329 634 303.5 668.5Q278 703 227 703Q175 703 143.5 672.0Q112 641 112 590Q112 560 120.5 531.0Q129 502 154.0 473.5Q179 445 226 415ZM217 18Q277 18 311.5 54.0Q346 90 346 151Q346 202 327.5 238.5Q309 275 278.0 302.5Q247 330 207 353Q194 362 181 353Q89 290 89 169Q89 131 101.0 96.0Q113 61 141.0 39.5Q169 18 217 18Z"),
    "9": (402, "M90 -8Q80 -10 75.5 -6.0Q71 -2 71 4Q71 13 82 18Q159 47 209.0 115.5Q259 184 278 302Q280 310 276.0 312.0Q272 314 266 309Q235 285 190 285Q143 285 106.0 314.0Q69 343 47.5 392.5Q26 442 26 502Q26 563 49.0 614.5Q72 666 110.5 698.0Q149 730 196 730Q247 730 285.0 696.0Q323 662 344.5 601.5Q366 541 366 460Q366 336 328.5 237.5Q291 139 228.5 76.0Q166 13 90 -8ZM98 507Q98 310 191 310Q242 310 268.0 363.0Q294 416 294 513Q294 606 269.5 654.5Q245 703 195 703Q98 703 98 507Z"),
    ",": (217, "M76 -156Q65 -167 57 -160Q48 -153 60 -141Q89 -112 101.0 -87.0Q113 -62 113 -35Q113 -19 105.0 -10.5Q97 -2 87.0 5.0Q77 12 69.0 21.5Q61 31 61 49Q61 69 74.5 82.5Q88 96 109 96Q134 96 148.5 78.0Q163 60 163 29Q163 -24 138.5 -73.5Q114 -123 76 -156Z"),
    " ": (227, ""),
    "a": (468, "M247 23 300 188H312Q273 131 243 92Q212 54 187 32Q162 10 141 1Q120 -9 100 -9Q73 -9 53 1Q33 12 22 33Q11 55 11 89Q11 129 26 176Q41 222 67 268Q94 315 129 353Q165 392 206 415Q248 438 293 438Q321 438 341 427Q360 416 376 394L358 369Q353 383 339 392Q325 402 304 402Q268 402 236 379Q203 357 176 320Q149 284 129 242Q109 200 98 161Q86 123 86 96Q86 73 99 63Q111 52 130 52Q146 52 171 66Q195 80 222 105Q249 130 274 165Q298 200 313 241L375 430L430 436H446L317 36L308 55Q324 52 346 59Q367 66 391 81Q415 96 439 119L452 105Q397 41 357 15Q317 -10 283 -10Q261 -10 251 -1Q242 8 247 23Z"),
    "d": (472, "M364 371Q358 386 344 397Q330 407 308 407Q271 407 238 384Q205 361 177 323Q150 286 129 244Q109 202 98 163Q87 124 87 97Q87 74 99 63Q111 52 130 52Q144 52 164 61Q184 71 206 88Q228 105 249 129Q271 152 289 181Q307 209 318 241L441 636Q432 644 423 651Q414 658 403 664Q393 670 378 676L382 687L521 713H532L322 36L313 55Q329 52 350 59Q372 66 396 81Q420 96 445 119L458 105Q402 41 362 16Q322 -10 288 -10Q266 -10 256 -1Q246 9 252 25L304 188H317Q277 130 246 91Q215 53 189 32Q163 10 142 1Q120 -9 100 -9Q74 -9 53 1Q33 12 22 34Q11 56 11 91Q11 130 26 177Q41 224 68 271Q95 318 131 357Q167 396 210 419Q252 443 297 443Q327 443 346 432Q366 420 382 398Z"),
    "e": (374, "M253 414Q223 414 199 395Q175 377 157 347Q138 316 126 280Q114 244 107 208Q101 172 101 142Q101 91 121 69Q142 47 175 47Q198 47 219 56Q240 64 259 86Q279 107 297 145L323 145Q297 85 272 51Q247 17 218 4Q189 -10 151 -10Q114 -10 86 5Q58 20 43 49Q27 78 27 120Q27 173 40 221Q52 270 75 310Q98 351 128 381Q158 412 194 429Q229 446 267 446Q302 446 324 433Q346 421 356 402Q366 382 366 359Q366 338 358 316Q349 295 334 282Q307 270 277 258Q248 247 218 236Q187 225 156 214Q125 203 94 194L96 227Q145 241 180 255Q216 269 239 283Q262 296 276 310Q289 324 295 338Q300 352 300 366Q300 380 295 391Q289 401 279 407Q269 414 253 414Z"),
    "g": (400, "M415 372Q405 372 397 377Q390 381 381 388Q372 395 360 401Q348 408 330 413Q312 418 285 418L275 440Q316 434 344 436Q372 438 393 442Q414 446 434 446Q447 446 453 440Q459 434 459 422Q459 411 456 402Q452 393 446 386Q439 379 431 376Q424 372 415 372ZM165 156Q183 156 200 166Q218 175 234 192Q250 210 262 234Q274 258 281 287Q288 317 288 351Q288 386 276 401Q264 416 243 416Q225 416 207 407Q190 397 174 380Q158 363 146 339Q134 315 127 285Q120 256 120 221Q120 187 132 172Q144 156 165 156ZM247 445Q282 445 306 431Q330 417 343 391Q356 365 356 330Q356 289 340 253Q325 216 297 188Q270 159 235 143Q200 127 160 127Q125 127 101 141Q77 156 64 181Q52 207 52 242Q52 282 67 319Q83 356 110 384Q137 413 173 429Q208 445 247 445ZM151 -261Q102 -261 64 -254Q25 -246 -1 -231Q-27 -216 -41 -194Q-55 -173 -55 -145Q-55 -113 -34 -89Q-12 -65 30 -49Q72 -33 137 -26H179V-37Q140 -39 108 -46Q77 -54 55 -67Q33 -80 21 -98Q9 -116 9 -137Q9 -166 25 -187Q41 -208 73 -220Q104 -232 151 -232Q199 -232 230 -219Q260 -207 275 -188Q290 -168 290 -146Q290 -126 280 -111Q271 -95 251 -83Q231 -71 200 -60Q170 -49 130 -37Q92 -26 73 -12Q53 3 46 19Q39 36 39 52Q39 73 50 90Q62 108 85 122Q108 136 139 145L160 135Q128 130 112 116Q96 103 96 86Q96 78 99 71Q103 63 113 55Q124 47 144 38Q163 29 195 18Q256 -2 290 -23Q324 -45 337 -69Q351 -93 351 -124Q351 -153 337 -179Q323 -204 297 -222Q271 -241 234 -251Q197 -261 151 -261Z"),
    "i": (270, "M32 21 166 390 179 379Q164 380 143 371Q122 363 99 346Q76 330 53 304L39 318Q75 368 104 396Q134 423 160 434Q185 446 208 446Q228 446 237 437Q247 429 241 415L108 36L100 55Q115 53 136 59Q157 65 182 81Q206 96 231 119L244 105Q208 61 178 36Q148 11 122 1Q97 -10 74 -10Q47 -10 37 -2Q27 5 32 21ZM203 652Q203 668 210 681Q217 694 230 702Q243 709 260 709Q286 709 302 693Q318 676 318 652Q318 636 310 623Q303 610 290 603Q277 595 260 595Q234 595 218 612Q203 628 203 652Z"),
    "l": (247, "M202 636Q193 644 185 651Q176 658 165 664Q154 670 140 676L143 687L283 713H294L90 41L83 55Q99 53 120 59Q141 66 165 81Q190 96 215 119L228 105Q192 61 161 36Q131 11 106 1Q81 -10 58 -10Q34 -10 22 -3Q11 4 16 21Z"),
    "m": (732, "M569 36 569 54Q585 54 606 61Q626 68 649 83Q672 98 695 119L709 105Q673 62 642 36Q611 11 586 1Q560 -10 537 -10Q505 -10 497 0Q490 9 501 38L609 315Q614 328 616 338Q619 347 619 355Q619 369 611 376Q602 383 582 383Q559 383 532 365Q505 346 478 314Q451 281 427 239Q404 196 387 148L339 0H269L375 319Q377 326 379 332Q381 339 382 345Q383 351 383 356Q383 369 375 376Q367 383 348 383Q324 383 297 364Q270 344 243 310Q216 275 193 230Q170 184 154 133L113 0H44L160 379Q159 380 157 381Q155 382 152 382Q135 382 118 374Q101 367 83 347Q65 328 45 292L28 299Q50 356 75 387Q100 419 128 432Q155 445 183 445Q193 445 202 444Q212 443 221 441Q230 438 239 435L182 253H179Q212 310 240 347Q267 385 291 406Q316 428 338 437Q360 446 382 446Q422 446 439 430Q456 415 456 390Q456 374 451 354Q446 333 437 306L426 272H422Q451 321 477 354Q503 388 527 408Q551 428 573 437Q596 446 618 446Q659 446 675 430Q691 414 691 387Q691 371 686 349Q681 328 669 298Z"),
    "n": (514, "M45 292 28 299Q50 356 75 387Q100 419 128 432Q155 445 183 445Q193 445 202 444Q212 443 221 441Q230 438 239 435L178 239H175Q199 281 226 318Q252 356 280 384Q308 412 337 428Q367 444 397 444Q439 444 455 426Q471 408 471 379Q471 363 466 344Q461 324 451 299L350 36L349 54Q366 54 386 61Q407 68 429 83Q452 98 475 119L489 105Q453 62 422 36Q392 11 366 1Q340 -10 317 -10Q285 -10 277 0Q270 9 281 38L389 313Q394 326 397 337Q400 347 400 356Q400 369 391 376Q383 384 362 384Q337 384 307 363Q277 343 248 307Q218 272 194 227Q169 182 154 133L113 0H44L160 379Q159 380 157 381Q155 382 152 382Q135 382 118 374Q101 367 83 347Q65 328 45 292Z"),
    "o": (428, "M269 446Q309 446 338 428Q367 411 382 379Q398 346 398 299Q398 240 379 184Q361 129 328 85Q296 41 252 16Q209 -10 158 -10Q119 -10 90 7Q61 24 45 57Q30 90 30 136Q30 196 48 251Q67 306 99 350Q132 394 175 420Q219 446 269 446ZM159 22Q185 22 210 40Q234 57 255 88Q277 119 292 158Q308 196 317 239Q326 281 326 322Q326 369 312 392Q298 414 268 414Q242 414 218 396Q193 378 172 347Q151 317 135 278Q119 239 110 197Q101 154 101 113Q101 67 115 44Q129 22 159 22Z"),
    "p": (488, "M156 141Q150 119 148 106Q147 93 147 86Q147 59 161 40Q175 21 209 21Q232 21 257 37Q282 54 306 82Q330 111 348 147Q367 184 378 225Q389 267 389 309Q389 346 376 364Q363 382 334 382Q315 382 294 371Q274 360 254 340Q235 321 218 296Q201 271 188 244Q176 216 168 190ZM90 39 128 37 59 -210 144 -233 137 -251H-90L-83 -233L-9 -210L155 379Q155 381 154 381Q153 382 151 382Q134 382 117 374Q99 367 81 347Q63 328 44 292L27 299Q49 356 74 387Q98 419 125 433Q151 446 178 446Q192 446 206 443Q219 440 232 436L184 257L180 270Q212 333 244 371Q276 410 307 428Q338 446 365 446Q418 446 442 412Q466 378 466 331Q466 280 452 231Q439 182 414 138Q390 95 357 61Q324 28 285 9Q246 -10 203 -10Q170 -10 138 2Q106 14 90 39Z"),
    "q": (440, "M171 -210 300 188H312Q273 130 242 92Q211 54 186 32Q161 10 140 1Q119 -9 100 -9Q73 -9 53 1Q33 12 22 33Q11 55 11 89Q11 128 26 175Q41 222 67 268Q93 314 129 353Q164 391 206 415Q248 438 293 438Q322 438 341 427Q361 415 377 393L359 367Q354 382 339 392Q325 402 303 402Q267 402 235 379Q202 356 175 319Q148 283 128 241Q108 199 97 161Q86 122 86 96Q86 73 99 63Q111 52 129 52Q146 52 170 66Q195 80 222 105Q249 130 274 165Q298 200 313 241L363 394L376 436H445L239 -210L304 -233L298 -251H70L75 -233Z"),
    "r": (377, "M160 379Q159 380 157 381Q155 382 152 382Q135 382 118 374Q101 367 83 347Q65 328 45 292L28 299Q50 356 75 387Q100 419 128 432Q155 445 183 445Q193 445 202 444Q212 443 221 441Q230 438 239 435L185 261H183Q216 326 246 367Q276 408 305 427Q334 446 363 446Q392 446 406 432Q419 418 419 396Q419 379 411 366Q403 353 389 346Q376 339 360 339Q354 339 350 343Q345 347 339 358Q334 369 328 374Q322 379 315 379Q302 379 286 367Q270 355 252 333Q235 312 217 282Q200 252 184 216Q168 180 156 140L113 0H44Z"),
    "s": (324, "M47 102Q53 98 59 89Q65 80 79 59Q93 38 106 30Q119 22 133 22Q154 22 171 30Q187 37 196 52Q206 67 206 88Q206 103 201 118Q196 133 183 153Q171 172 148 198Q126 225 113 245Q100 266 94 284Q89 302 89 319Q89 354 105 383Q122 411 153 429Q185 446 230 446Q264 446 284 437Q305 428 315 414Q325 399 325 382Q325 370 320 360Q314 351 305 346Q295 340 281 340Q277 344 270 351Q264 358 251 376Q238 394 225 403Q211 411 198 411Q171 411 156 396Q141 381 141 354Q141 342 146 328Q151 314 164 295Q177 275 198 248Q221 222 234 199Q246 177 252 158Q258 139 258 122Q258 84 238 54Q218 25 184 7Q149 -10 105 -10Q69 -10 45 0Q22 10 11 25Q-1 41 -1 59Q-1 71 5 81Q11 91 22 97Q32 102 47 102Z"),
    "t": (300, "M64 397 73 436H322L314 397ZM131 107Q129 99 127 92Q126 86 125 81Q124 76 124 72Q124 64 128 60Q131 56 136 56Q147 56 166 68Q184 80 207 102Q230 125 255 157L273 145Q250 109 227 80Q204 52 183 32Q161 12 141 1Q122 -9 103 -9Q82 -9 69 3Q55 16 55 46Q55 60 58 77Q61 95 68 119L184 527H253Z"),
    "u": (489, "M272 19 326 193H330Q293 130 263 90Q234 49 209 28Q184 6 162 -2Q140 -10 118 -10Q82 -10 66 6Q50 22 50 49Q50 65 55 86Q60 107 70 133L170 399L183 379Q167 381 145 373Q122 365 98 347Q73 330 48 304L33 318Q69 366 100 394Q130 422 157 434Q184 446 208 446Q230 446 240 438Q250 430 244 415L131 113Q128 102 125 93Q123 84 123 77Q123 65 131 58Q138 52 155 52Q176 52 203 71Q230 90 258 123Q286 157 310 202Q334 247 350 299L393 436H462L340 40L340 55Q356 53 377 59Q399 66 423 81Q447 96 471 119L484 105Q430 39 389 14Q348 -10 314 -10Q287 -10 278 -3Q268 4 272 19Z"),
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

# Has no repo names, because private repos are read here and this job's logs are public.
LANGUAGES = """
query($user: String!, $after: String) {
  user(login: $user) {
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes { languages(first: 100) { edges { size node { name } } } }
    }
  }
}
"""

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


def fetch(url, body=None, token=None):
    headers = {"User-Agent": USER}
    if body:
        headers["Authorization"] = f"Bearer {token or os.environ['GITHUB_TOKEN']}"
        body = json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=30) as response:
        return response.read().decode()


def graphql(query, token=None, **variables):
    result = json.loads(fetch("https://api.github.com/graphql", {"query": query, "variables": variables}, token))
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


def width(value):
    return sum(GLYPHS[char][0] for char in value) / 1000


def text(value, y, size, fill):
    scale, x, paths = size / 1000, 0, []
    for char in value:
        advance, path = GLYPHS[char]
        paths.append(f'<path transform="translate({x:.1f} {y:.1f}) scale({scale:.4f} -{scale:.4f})" d="{path}"/>')
        x += advance * scale
    return f'<g fill="{fill}">{"".join(paths)}</g>'


def svg(name, title, width, height, draw):
    """Writes the light and dark version of one image and returns the HTML that shows it."""
    for theme, colors in COLORS.items():
        (ROOT / f"images/{name}-{theme}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">'
            f"<title>{title}</title>{draw(*colors)}</svg>\n"
        )
    shown = "100%" if width == 846 else width
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="./images/{name}-dark.svg">'
        f'<img src="./images/{name}-light.svg" alt="{title}" width="{shown}"></picture>'
    )


def headline(total):
    number = f"{total:,}"
    size = min(846 / width(number), 480)  # keeps a short number from growing taller than the page
    return svg(
        "contributions",
        f"{number} contributions in the last 12 months",
        846,
        round(size * 0.94),
        lambda ink, muted, line: text(number, size * 0.74 + 8, size, ink),
    )


def tile(name, count, label):
    return svg(
        name,
        f"{count:,} {label}",
        148,
        92,
        lambda ink, muted, line: f'<path d="M0 .5H136" stroke="{line}"/>' + text(f"{count:,}", 52, 52, ink) + text(label, 78, 18, muted),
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


def language_sizes():
    """Bytes per language in own repos. Without LANGUAGES_TOKEN, only public repos are visible."""
    sizes, after = {}, None
    while True:
        page = graphql(LANGUAGES, os.environ.get("LANGUAGES_TOKEN"), user=USER, after=after)["user"]["repositories"]
        for repo in page["nodes"]:
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                # File size says little about how much of these was written by hand
                if name not in ("HTML", "CSS", "Jupyter Notebook"):
                    sizes[name] = sizes.get(name, 0) + edge["size"]
        if not page["pageInfo"]["hasNextPage"]:
            return sizes
        after = page["pageInfo"]["endCursor"]


def main():
    total = parse_total(fetch(f"https://github.com/users/{USER}/contributions"))
    data = graphql(QUERY, user=USER)
    active = graphql(COMMITS, user=USER, id=data["user"]["id"])["user"]["repositories"]["nodes"]
    if data["user"]["repositories"]["pageInfo"]["hasNextPage"]:
        raise RuntimeError("More than 100 public repos: page the query, or the totals are too low")

    repos = data["user"]["repositories"]["nodes"]
    stars = sum(repo["stargazerCount"] for repo in repos)
    sizes = language_sizes()
    top = sorted(sizes, key=sizes.get, reverse=True)[:4]
    languages = " · ".join(f"{name} {100 * sizes[name] / sum(sizes.values()):.0f}%" for name in top)

    tiles = " ".join(
        [
            tile("stars", stars, "stars"),
            tile("pull-requests", data["prs"]["issueCount"], "pull requests"),
            tile("merged", data["merged"]["issueCount"], "merged"),
            tile("issues", data["issues"]["issueCount"], "issues opened"),
        ]
    )
    readme = f"""\
<!-- Written by update.py every day. Edit the text there, not here. -->

<p>{headline(total)}</p>

contributions in the last 12 months

{languages}

All time, public repos:

<p>{tiles}</p>

Recently worked on:

{recent(active, data["elsewhere"]["nodes"])}
"""
    (ROOT / "README.md").write_text(readme)


if __name__ == "__main__":
    main()
