target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.2.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

; MODULE: main

; -- print includes --
; from included ctypes64
%Str = type %Str8
%Char = type %Char8
%ConstChar = type %Char
%SignedChar = type %Int8
%UnsignedChar = type %Nat8
%Short = type %Int16
%UnsignedShort = type %Nat16
%Int = type %Int32
%UnsignedInt = type %Nat32
%LongInt = type %Int64
%UnsignedLongInt = type %Nat64
%Long = type %Int64
%UnsignedLong = type %Nat64
%LongLong = type %Int64
%UnsignedLongLong = type %Nat64
%LongLongInt = type %Int64
%UnsignedLongLongInt = type %Nat64
%Float = type %Float32
%Double = type %Float64
%LongDouble = type %Float64
%SizeT = type %UnsignedLongInt
%SSizeT = type %LongInt
%IntPtrT = type %Nat64
%PtrDiffT = type %Int64
%OffT = type %Int64
%USecondsT = type %Nat32
%PIDT = type %Int32
%UIDT = type %Nat32
%GIDT = type %Nat32
; from included math
declare %Double @acos(%Double %x)
declare %Double @asin(%Double %x)
declare %Double @atan(%Double %x)
declare %Double @atan2(%Double %a, %Double %b)
declare %Double @cos(%Double %x)
declare %Double @sin(%Double %x)
declare %Double @tan(%Double %x)
declare %Double @cosh(%Double %x)
declare %Double @sinh(%Double %x)
declare %Double @tanh(%Double %x)
declare %Double @exp(%Double %x)
declare %Double @frexp(%Double %a, ptr %i)
declare %Double @ldexp(%Double %a, %Int %i)
declare %Double @log(%Double %x)
declare %Double @log10(%Double %x)
declare %Double @modf(%Double %a, ptr %b)
declare %Double @pow(%Double %a, %Double %b)
declare %Double @sqrt(%Double %x)
declare %Double @ceil(%Double %x)
declare %Double @fabs(%Double %x)
declare %Double @floor(%Double %x)
declare %Double @fmod(%Double %a, %Double %b)
declare %LongDouble @acosl(%LongDouble %x)
declare %LongDouble @asinl(%LongDouble %x)
declare %LongDouble @atanl(%LongDouble %x)
declare %LongDouble @atan2l(%LongDouble %a, %LongDouble %b)
declare %LongDouble @cosl(%LongDouble %x)
declare %LongDouble @sinl(%LongDouble %x)
declare %LongDouble @tanl(%LongDouble %x)
declare %LongDouble @acoshl(%LongDouble %x)
declare %LongDouble @asinhl(%LongDouble %x)
declare %LongDouble @atanhl(%LongDouble %x)
declare %LongDouble @coshl(%LongDouble %x)
declare %LongDouble @sinhl(%LongDouble %x)
declare %LongDouble @tanhl(%LongDouble %x)
declare %LongDouble @expl(%LongDouble %x)
declare %LongDouble @exp2l(%LongDouble %x)
declare %LongDouble @expm1l(%LongDouble %x)
declare %LongDouble @frexpl(%LongDouble %a, ptr %i)
declare %Int @ilogbl(%LongDouble %x)
declare %LongDouble @ldexpl(%LongDouble %a, %Int %i)
declare %LongDouble @logl(%LongDouble %x)
declare %LongDouble @log10l(%LongDouble %x)
declare %LongDouble @log1pl(%LongDouble %x)
declare %LongDouble @log2l(%LongDouble %x)
declare %LongDouble @logbl(%LongDouble %x)
declare %LongDouble @modfl(%LongDouble %a, ptr %b)
declare %LongDouble @scalbnl(%LongDouble %a, %Int %i)
declare %LongDouble @scalblnl(%LongDouble %a, %LongInt %i)
declare %LongDouble @cbrtl(%LongDouble %x)
declare %LongDouble @fabsl(%LongDouble %x)
declare %LongDouble @hypotl(%LongDouble %a, %LongDouble %b)
declare %LongDouble @powl(%LongDouble %a, %LongDouble %b)
declare %LongDouble @sqrtl(%LongDouble %x)
declare %LongDouble @erfl(%LongDouble %x)
declare %LongDouble @erfcl(%LongDouble %x)
declare %LongDouble @lgammal(%LongDouble %x)
declare %LongDouble @tgammal(%LongDouble %x)
declare %LongDouble @ceill(%LongDouble %x)
declare %LongDouble @floorl(%LongDouble %x)
declare %LongDouble @nearbyintl(%LongDouble %x)
declare %LongDouble @rintl(%LongDouble %x)
declare %LongInt @lrintl(%LongDouble %x)
declare %LongLongInt @llrintl(%LongDouble %x)
declare %LongDouble @roundl(%LongDouble %x)
declare %LongInt @lroundl(%LongDouble %x)
declare %LongLongInt @llroundl(%LongDouble %x)
declare %LongDouble @truncl(%LongDouble %x)
declare %LongDouble @fmodl(%LongDouble %a, %LongDouble %b)
declare %LongDouble @remainderl(%LongDouble %a, %LongDouble %b)
declare %LongDouble @remquol(%LongDouble %a, %LongDouble %b, ptr %i)
declare %LongDouble @copysignl(%LongDouble %a, %LongDouble %b)
declare %LongDouble @nanl(ptr %x)
declare %LongDouble @nextafterl(%LongDouble %a, %LongDouble %b)
declare %LongDouble @nexttowardl(%LongDouble %a, %LongDouble %b)
declare %LongDouble @fdiml(%LongDouble %a, %LongDouble %b)
declare %LongDouble @fmaxl(%LongDouble %a, %LongDouble %b)
declare %LongDouble @fminl(%LongDouble %a, %LongDouble %b)
declare %LongDouble @fmal(%LongDouble %a, %LongDouble %b, %LongDouble %c)
; from included stdlib
declare void @abort()
declare %Int @abs(%Int %x)
declare %Int @atexit(ptr %x)
declare %Double @atof(ptr %nptr)
declare %Int @atoi(ptr %nptr)
declare %LongInt @atol(ptr %nptr)
declare ptr @calloc(%SizeT %num, %SizeT %size)
declare void @exit(%Int %x)
declare void @free(ptr %ptr)
declare ptr @getenv(ptr %name)
declare %LongInt @labs(%LongInt %x)
declare ptr @secure_getenv(ptr %name)
declare ptr @malloc(%SizeT %size)
declare %Int @system(ptr %string)
; from included stdio
%FILE = type opaque
%FposT = type %Nat8
%CharStr = type %Str
%ConstCharStr = type %CharStr
declare %Int @fclose(ptr %f)
declare %Int @feof(ptr %f)
declare %Int @ferror(ptr %f)
declare %Int @fflush(ptr %f)
declare %Int @fgetpos(ptr %f, ptr %pos)
declare ptr @fopen(ptr %fname, ptr %mode)
declare %SizeT @fread(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare %SizeT @fwrite(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare ptr @freopen(ptr %fname, ptr %mode, ptr %f)
declare %Int @fseek(ptr %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(ptr %f, ptr %pos)
declare %LongInt @ftell(ptr %f)
declare %Int @remove(ptr %fname)
declare %Int @rename(ptr %old_filename, ptr %new_filename)
declare void @rewind(ptr %f)
declare void @setbuf(ptr %f, ptr %buf)
declare %Int @setvbuf(ptr %f, ptr %buf, %Int %mode, %SizeT %size)
declare ptr @tmpfile()
declare ptr @tmpnam(ptr %str)
declare %Int @printf(ptr %str, ...)
declare %Int @scanf(ptr %str, ...)
declare %Int @fprintf(ptr %f, ptr %format, ...)
declare %Int @fscanf(ptr %f, ptr %format, ...)
declare %Int @sscanf(ptr %buf, ptr %format, ...)
declare %Int @sprintf(ptr %buf, ptr %format, ...)
declare %Int @snprintf(ptr %buf, %SizeT %size, ptr %format, ...)
declare %Int @vfprintf(ptr %f, ptr %format, %__VA_List %args)
declare %Int @vprintf(ptr %format, %__VA_List %args)
declare %Int @vsprintf(ptr %str, ptr %format, %__VA_List %args)
declare %Int @vsnprintf(ptr %str, %SizeT %n, ptr %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(ptr %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, ptr %format, %__VA_List %arg)
declare %Int @fgetc(ptr %f)
declare %Int @fputc(%Int %char, ptr %f)
declare ptr @fgets(ptr %str, %Int %n, ptr %f)
declare %Int @fputs(ptr %str, ptr %f)
declare %Int @getc(ptr %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, ptr %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(ptr %str)
declare %Int @ungetc(%Int %char, ptr %f)
declare void @perror(ptr %str)
; -- end print includes --
; -- print imports 'main' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'main' --
; -- strings --
@.str1 = private constant [15 x i8] [i8 112, i8 111, i8 105, i8 110, i8 116, i8 40, i8 37, i8 102, i8 44, i8 32, i8 37, i8 102, i8 41, i8 10, i8 0]
@.str2 = private constant [18 x i8] [i8 108, i8 105, i8 110, i8 101, i8 32, i8 108, i8 101, i8 110, i8 103, i8 116, i8 104, i8 32, i8 61, i8 32, i8 37, i8 102, i8 10, i8 0]
; -- endstrings --
%main_Point = type {
	%Double,
	%Double
}

%main_Line = type {
	%main_Point,
	%main_Point
}

@line = internal global %main_Line {
	%main_Point {
		%Double 0.0,
		%Double 0.0
	},
	%main_Point {
		%Double 1.0,
		%Double 1.0
	}
}
define internal %Double @max(%Double %a, %Double %b) alwaysinline {
; if_0
	%1 = fcmp ogt %Double %a, %b
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret %Double %a
3:
	br label %4
4:
	; endif_0
	ret %Double %b
}

define internal %Double @min(%Double %a, %Double %b) alwaysinline {
; if_0
	%1 = fcmp olt %Double %a, %b
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret %Double %a
3:
	br label %4
4:
	; endif_0
	ret %Double %b
}

%main_Point.regs = type [2 x %Float64]
define internal %Double @distance(%main_Point.regs %__a, %main_Point.regs %__b) {
	%a = alloca %main_Point.regs
	store %main_Point.regs %__a, ptr %a
	%b = alloca %main_Point.regs
	store %main_Point.regs %__b, ptr %b
	%1 = getelementptr %main_Point, ptr %a, %Int32 0, %Int32 0
	%2 = load %Double, ptr %1
	%3 = getelementptr %main_Point, ptr %b, %Int32 0, %Int32 0
	%4 = load %Double, ptr %3
	%5 = call %Double @max(%Double %2, %Double %4)
	%6 = getelementptr %main_Point, ptr %a, %Int32 0, %Int32 0
	%7 = load %Double, ptr %6
	%8 = getelementptr %main_Point, ptr %b, %Int32 0, %Int32 0
	%9 = load %Double, ptr %8
	%10 = call %Double @min(%Double %7, %Double %9)
	%dx = fsub %Double %5, %10
	%11 = getelementptr %main_Point, ptr %a, %Int32 0, %Int32 1
	%12 = load %Double, ptr %11
	%13 = getelementptr %main_Point, ptr %b, %Int32 0, %Int32 1
	%14 = load %Double, ptr %13
	%15 = call %Double @max(%Double %12, %Double %14)
	%16 = getelementptr %main_Point, ptr %a, %Int32 0, %Int32 1
	%17 = load %Double, ptr %16
	%18 = getelementptr %main_Point, ptr %b, %Int32 0, %Int32 1
	%19 = load %Double, ptr %18
	%20 = call %Double @min(%Double %17, %Double %19)
	%dy = fsub %Double %15, %20
	%dx2 = call %Double @pow(%Double %dx, %Double 2.0)
	%dy2 = call %Double @pow(%Double %dy, %Double 2.0)
	%21 = fadd %Double %dx2, %dy2
	%22 = call %Double @sqrt(%Double %21)
	ret %Double %22
}

%main_Line.regs = type [4 x %Float64]
define internal %Double @lineLength(%main_Line.regs %__line) {
	%.tmp1 = alloca %main_Point.regs
	%.tmp2 = alloca %main_Point.regs
	%line = alloca %main_Line.regs
	store %main_Line.regs %__line, ptr %line
	%1 = getelementptr %main_Line, ptr %line, %Int32 0, %Int32 0
	%2 = load %main_Point, ptr %1
	store %main_Point %2, ptr %.tmp1
	%3 = load %main_Point.regs, ptr %.tmp1
	%4 = getelementptr %main_Line, ptr %line, %Int32 0, %Int32 1
	%5 = load %main_Point, ptr %4
	store %main_Point %5, ptr %.tmp2
	%6 = load %main_Point.regs, ptr %.tmp2
	%7 = call %Double @distance(%main_Point.regs %3, %main_Point.regs %6)
	ret %Double %7
}

define internal void @ptr_example() {
	%ptr_p = call ptr @malloc(%SizeT 16)
	%1 = getelementptr %main_Point, ptr %ptr_p, %Int32 0, %Int32 0
	store %Double 1.0e+01, ptr %1
	%2 = getelementptr %main_Point, ptr %ptr_p, %Int32 0, %Int32 1
	store %Double 2.0e+01, ptr %2
	%3 = getelementptr %main_Point, ptr %ptr_p, %Int32 0, %Int32 0
	%4 = load %Double, ptr %3
	%5 = getelementptr %main_Point, ptr %ptr_p, %Int32 0, %Int32 1
	%6 = load %Double, ptr %5
	%7 = call %Int (ptr, ...) @printf(ptr @.str1, %Double %4, %Double %6)
	ret void
}

define %Int @main() {
	%.tmp1 = alloca %main_Line.regs
	%1 = load %main_Line, ptr @line
	store %main_Line %1, ptr %.tmp1
	%2 = load %main_Line.regs, ptr %.tmp1
	%len = call %Double @lineLength(%main_Line.regs %2)
	%3 = call %Int (ptr, ...) @printf(ptr @.str2, %Double %len)
	call void @ptr_example()
	ret %Int 0
}
