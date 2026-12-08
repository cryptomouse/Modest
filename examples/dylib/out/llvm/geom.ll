
target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.0.0"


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
%__VA_List = type i8*
declare void @llvm.memcpy.p0.p0.i32(i8*, i8*, i32, i1)
declare void @llvm.memmove.p0.p0.i32(i8*, i8*, i32, i1)
declare void @llvm.memset.p0.i32(i8*, i8, i32, i1)

declare i8* @llvm.stacksave()

declare void @llvm.stackrestore(i8*)


; MODULE: geom

; -- print includes --
; from included ctypes64
%Str = type %Str8;
%Char = type %Char8;
%ConstChar = type %Char;
%SignedChar = type %Int8;
%UnsignedChar = type %Nat8;
%Short = type %Int16;
%UnsignedShort = type %Nat16;
%Int = type %Int32;
%UnsignedInt = type %Nat32;
%LongInt = type %Int64;
%UnsignedLongInt = type %Nat64;
%Long = type %Int64;
%UnsignedLong = type %Nat64;
%LongLong = type %Int64;
%UnsignedLongLong = type %Nat64;
%LongLongInt = type %Int64;
%UnsignedLongLongInt = type %Nat64;
%Float = type %Float32;
%Double = type %Float64;
%LongDouble = type %Float64;
%SizeT = type %UnsignedLongInt;
%SSizeT = type %LongInt;
%IntPtrT = type %Nat64;
%PtrDiffT = type %Int64;
%OffT = type %Int64;
%USecondsT = type %Nat32;
%PIDT = type %Int32;
%UIDT = type %Nat32;
%GIDT = type %Nat32;
; from included stdio
%FILE = type opaque;
%FposT = type %Nat8;
%CharStr = type %Str;
%ConstCharStr = type %CharStr;
declare %Int @fclose(%FILE* %f)
declare %Int @feof(%FILE* %f)
declare %Int @ferror(%FILE* %f)
declare %Int @fflush(%FILE* %f)
declare %Int @fgetpos(%FILE* %f, %FposT* %pos)
declare %FILE* @fopen(%ConstCharStr* %fname, %ConstCharStr* %mode)
declare %SizeT @fread(i8* %buf, %SizeT %size, %SizeT %count, %FILE* %f)
declare %SizeT @fwrite(i8* %buf, %SizeT %size, %SizeT %count, %FILE* %f)
declare %FILE* @freopen(%ConstCharStr* %fname, %ConstCharStr* %mode, %FILE* %f)
declare %Int @fseek(%FILE* %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(%FILE* %f, %FposT* %pos)
declare %LongInt @ftell(%FILE* %f)
declare %Int @remove(%ConstCharStr* %fname)
declare %Int @rename(%ConstCharStr* %old_filename, %ConstCharStr* %new_filename)
declare void @rewind(%FILE* %f)
declare void @setbuf(%FILE* %f, %CharStr* %buf)
declare %Int @setvbuf(%FILE* %f, %CharStr* %buf, %Int %mode, %SizeT %size)
declare %FILE* @tmpfile()
declare %CharStr* @tmpnam(%CharStr* %str)
declare %Int @printf(%ConstCharStr* %str, ...)
declare %Int @scanf(%ConstCharStr* %str, ...)
declare %Int @fprintf(%FILE* %f, %Str* %format, ...)
declare %Int @fscanf(%FILE* %f, %ConstCharStr* %format, ...)
declare %Int @sscanf(%ConstCharStr* %buf, %ConstCharStr* %format, ...)
declare %Int @sprintf(%CharStr* %buf, %ConstCharStr* %format, ...)
declare %Int @snprintf(%CharStr* %buf, %SizeT %size, %ConstCharStr* %format, ...)
declare %Int @vfprintf(%FILE* %f, %ConstCharStr* %format, %__VA_List %args)
declare %Int @vprintf(%ConstCharStr* %format, %__VA_List %args)
declare %Int @vsprintf(%CharStr* %str, %ConstCharStr* %format, %__VA_List %args)
declare %Int @vsnprintf(%CharStr* %str, %SizeT %n, %ConstCharStr* %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(%CharStr* %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, %ConstCharStr* %format, %__VA_List %arg)
declare %Int @fgetc(%FILE* %f)
declare %Int @fputc(%Int %char, %FILE* %f)
declare %CharStr* @fgets(%CharStr* %str, %Int %n, %FILE* %f)
declare %Int @fputs(%ConstCharStr* %str, %FILE* %f)
declare %Int @getc(%FILE* %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, %FILE* %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(%ConstCharStr* %str)
declare %Int @ungetc(%Int %char, %FILE* %f)
declare void @perror(%ConstCharStr* %str)
; -- end print includes --
; -- print imports 'geom' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'geom' --
; -- strings --
@.str1 = private constant [26 x i8] [i8 104, i8 101, i8 108, i8 108, i8 111, i8 32, i8 102, i8 114, i8 111, i8 109, i8 32, i8 108, i8 105, i8 98, i8 103, i8 101, i8 111, i8 109, i8 46, i8 100, i8 121, i8 108, i8 105, i8 98, i8 10, i8 0]
; -- endstrings --
%geom_Vec2 = type {
	%Float64,
	%Float64
};

@calls = internal global %Nat32 0
define %geom_Vec2 @geom_add(%geom_Vec2 %__a, %geom_Vec2 %__b) {
	%a = alloca %geom_Vec2
	store %geom_Vec2 %__a, %geom_Vec2* %a
	%b = alloca %geom_Vec2
	store %geom_Vec2 %__b, %geom_Vec2* %b
	br label %.temps
.start:
	%1 = load %Nat32, %Nat32* @calls
	%2 = add %Nat32 %1, 1
	store %Nat32 %2, %Nat32* @calls
	%3 = getelementptr %geom_Vec2, %geom_Vec2* %a, %Int32 0, %Int32 0
	%4 = getelementptr %geom_Vec2, %geom_Vec2* %b, %Int32 0, %Int32 0
	%5 = load %Float64, %Float64* %3
	%6 = load %Float64, %Float64* %4
	%7 = fadd %Float64 %5, %6
	%8 = insertvalue %geom_Vec2 zeroinitializer, %Float64 %7, 0
	%9 = getelementptr %geom_Vec2, %geom_Vec2* %a, %Int32 0, %Int32 1
	%10 = getelementptr %geom_Vec2, %geom_Vec2* %b, %Int32 0, %Int32 1
	%11 = load %Float64, %Float64* %9
	%12 = load %Float64, %Float64* %10
	%13 = fadd %Float64 %11, %12
	%14 = insertvalue %geom_Vec2 %8, %Float64 %13, 1
	ret %geom_Vec2 %14
.temps:
	br label %.start
}

define %Float64 @geom_dot(%geom_Vec2 %__a, %geom_Vec2 %__b) {
	%a = alloca %geom_Vec2
	store %geom_Vec2 %__a, %geom_Vec2* %a
	%b = alloca %geom_Vec2
	store %geom_Vec2 %__b, %geom_Vec2* %b
	br label %.temps
.start:
	%1 = load %Nat32, %Nat32* @calls
	%2 = add %Nat32 %1, 1
	store %Nat32 %2, %Nat32* @calls
	%3 = getelementptr %geom_Vec2, %geom_Vec2* %a, %Int32 0, %Int32 0
	%4 = getelementptr %geom_Vec2, %geom_Vec2* %b, %Int32 0, %Int32 0
	%5 = load %Float64, %Float64* %3
	%6 = load %Float64, %Float64* %4
	%7 = fmul %Float64 %5, %6
	%8 = getelementptr %geom_Vec2, %geom_Vec2* %a, %Int32 0, %Int32 1
	%9 = getelementptr %geom_Vec2, %geom_Vec2* %b, %Int32 0, %Int32 1
	%10 = load %Float64, %Float64* %8
	%11 = load %Float64, %Float64* %9
	%12 = fmul %Float64 %10, %11
	%13 = fadd %Float64 %7, %12
	ret %Float64 %13
.temps:
	br label %.start
}

define %Nat32 @geom_callCount() {
	br label %.temps
.start:
	%1 = load %Nat32, %Nat32* @calls
	ret %Nat32 %1
.temps:
	br label %.start
}

define void @geom_hello() {
	br label %.temps
.start:
	%1 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([26 x i8]* @.str1 to [0 x i8]*))
	ret void
.temps:
	br label %.start
}


