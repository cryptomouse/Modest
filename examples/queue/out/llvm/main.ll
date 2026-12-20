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

; from import "queue"
%queue_Queue = type {
	%Nat32,
	%Nat32,
	%Nat32,
	%Nat32
}

declare zeroext %Bool @queue_init(ptr %q, %Nat32 %capacity)
declare void @queue_deinit(ptr %q)
declare void @queue_clear(ptr %q)
declare %Nat32 @queue_capacity(ptr %q)
declare %Nat32 @queue_size(ptr %q)
declare zeroext %Bool @queue_isEmpty(ptr %q)
declare zeroext %Bool @queue_isFull(ptr %q)
declare %Nat32 @queue_getPutPosition(ptr %q)
declare %Nat32 @queue_getGetPosition(ptr %q)

; end from import "queue"

; from import "bq"
%queueWord8_QueueWord8 = type {
	%queue_Queue,
	ptr
}

declare zeroext %Bool @queueWord8_init(ptr %q, ptr %buf, %Nat32 %capacity)
declare void @queueWord8_deinit(ptr %q)
declare %Nat32 @queueWord8_capacity(ptr %q)
declare %Nat32 @queueWord8_size(ptr %q)
declare zeroext %Bool @queueWord8_isFull(ptr %q)
declare zeroext %Bool @queueWord8_isEmpty(ptr %q)
declare zeroext %Bool @queueWord8_put(ptr %q, %Word8 zeroext %b)
declare zeroext %Bool @queueWord8_get(ptr %q, ptr %b)
declare %Nat32 @queueWord8_read(ptr %q, ptr %data, %Nat32 %len)
declare %Nat32 @queueWord8_write(ptr %q, ptr %data, %Nat32 %len)
declare void @queueWord8_clear(ptr %q)

; end from import "bq"

; from import "br"
%ringWord8_RingWord8 = type {
	%queue_Queue,
	ptr
}

declare zeroext %Bool @ringWord8_init(ptr %q, ptr %buf, %Nat32 %capacity)
declare void @ringWord8_deinit(ptr %q)
declare void @ringWord8_clear(ptr %q)
declare %Nat32 @ringWord8_capacity(ptr %q)
declare %Nat32 @ringWord8_size(ptr %q)
declare zeroext %Bool @ringWord8_isFull(ptr %q)
declare zeroext %Bool @ringWord8_isEmpty(ptr %q)
declare zeroext %Bool @ringWord8_put(ptr %q, %Word8 zeroext %b)
declare zeroext %Bool @ringWord8_get(ptr %q, ptr %b)

; end from import "br"
; -- end print imports 'main' --
; -- strings --
@.str1 = private constant [17 x i8] [i8 60, i8 113, i8 117, i8 101, i8 117, i8 101, i8 32, i8 105, i8 115, i8 32, i8 102, i8 117, i8 108, i8 108, i8 62, i8 10, i8 0]
@.str2 = private constant [12 x i8] [i8 98, i8 113, i8 46, i8 112, i8 117, i8 116, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
@.str3 = private constant [18 x i8] [i8 60, i8 113, i8 117, i8 101, i8 117, i8 101, i8 32, i8 105, i8 115, i8 32, i8 101, i8 109, i8 112, i8 116, i8 121, i8 62, i8 10, i8 0]
@.str4 = private constant [23 x i8] [i8 98, i8 113, i8 46, i8 103, i8 101, i8 116, i8 32, i8 61, i8 32, i8 37, i8 100, i8 44, i8 32, i8 114, i8 101, i8 115, i8 32, i8 61, i8 32, i8 37, i8 100, i8 10, i8 0]
@.str5 = private constant [16 x i8] [i8 98, i8 113, i8 46, i8 105, i8 110, i8 105, i8 116, i8 32, i8 102, i8 97, i8 105, i8 108, i8 101, i8 100, i8 10, i8 0]
; -- endstrings --
@bq0 = internal global %queueWord8_QueueWord8 zeroinitializer
@br0 = internal global %ringWord8_RingWord8 zeroinitializer
@ii = internal global %Int32 0
define internal void @fill(%Nat32 %n) {
	%i = alloca %Nat32, align 4
	store %Nat32 0, ptr %i
; while_1
	br label %1
1:
	; again_1
	%2 = load %Nat32, ptr %i
	%3 = icmp ult %Nat32 %2, %n
	br %Bool %3, label %4, label %19
4:
	; body_1
; if_0
	%5 = call zeroext %Bool @queueWord8_isFull(ptr @bq0)
	br %Bool %5, label %6, label %9
6:
	; then_0
	%7 = call %Int (ptr, ...) @printf(ptr @.str1)
	br label %19
8:
	br label %9
9:
	; endif_0
	%10 = load %Int32, ptr @ii
	%11 = call %Int (ptr, ...) @printf(ptr @.str2, %Int32 %10)
	%12 = load %Int32, ptr @ii
	%13 = trunc %Int32 %12 to %Word8
	%14 = call zeroext %Bool @queueWord8_put(ptr @bq0, %Word8 zeroext %13)
	%15 = load %Nat32, ptr %i
	%16 = add %Nat32 %15, 1
	store %Nat32 %16, ptr %i
	%17 = load %Int32, ptr @ii
	%18 = add %Int32 %17, 1
	store %Int32 %18, ptr @ii
	br label %1
19:
	; break_1
	ret void
}

define internal void @fetch(%Nat32 %n) {
	%i = alloca %Nat32, align 4
	%x = alloca %Word8, align 1
	store %Nat32 0, ptr %i
; while_1
	br label %1
1:
	; again_1
	%2 = load %Nat32, ptr %i
	%3 = icmp ult %Nat32 %2, %n
	br %Bool %3, label %4, label %18
4:
	; body_1
; if_0
	%5 = call zeroext %Bool @queueWord8_isEmpty(ptr @bq0)
	br %Bool %5, label %6, label %9
6:
	; then_0
	%7 = call %Int (ptr, ...) @printf(ptr @.str3)
	br label %18
8:
	br label %9
9:
	; endif_0
	store %Word8 0, ptr %x
	%res = call zeroext %Bool @queueWord8_get(ptr @bq0, ptr %x)
	%10 = load %Word8, ptr %x
	%11 = zext %Word8 %10 to %Int
	%12 = zext %Bool %res to %Word8
	%13 = zext %Word8 %12 to %Word32
	%14 = bitcast %Word32 %13 to %Int
	%15 = call %Int (ptr, ...) @printf(ptr @.str4, %Int %11, %Int %14)
	%16 = load %Nat32, ptr %i
	%17 = add %Nat32 %16, 1
	store %Nat32 %17, ptr %i
	br label %1
18:
	; break_1
	ret void
}

@qbuf = internal global [10 x %Word8] zeroinitializer
define %Int @main() {
; if_0
	%1 = call zeroext %Bool @queueWord8_init(ptr @bq0, ptr @qbuf, %Nat32 10)
	%2 = xor %Bool %1, 1
	br %Bool %2, label %3, label %6
3:
	; then_0
	%4 = call %Int (ptr, ...) @printf(ptr @.str5)
	ret %Int 1
5:
	br label %6
6:
	; endif_0
	call void @fill(%Nat32 3)
	call void @fetch(%Nat32 7)
	call void @fill(%Nat32 12)
	call void @fetch(%Nat32 7)
	call void @fill(%Nat32 3)
	call void @fetch(%Nat32 7)
	call void @queueWord8_deinit(ptr @bq0)
	ret %Int 0
}
