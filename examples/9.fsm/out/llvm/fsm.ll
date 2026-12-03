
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



%CPU.Word = type i64
define weak i1 @memeq(i8* %mem0, i8* %mem1, i64 %len) {
	%1 = udiv i64 %len, 8
	%2 = bitcast i8* %mem0 to [0 x %CPU.Word]*
	%3 = bitcast i8* %mem1 to [0 x %CPU.Word]*
	%4 = alloca i64
	store i64 0, i64* %4
	br label %again_1
again_1:
	%5 = load i64, i64* %4
	%6 = icmp ult i64 %5, %1
	br i1 %6 , label %body_1, label %break_1
body_1:
	%7 = load i64, i64* %4
	%8 = getelementptr inbounds [0 x %CPU.Word], [0 x %CPU.Word]* %2, i32 0, i64 %7
	%9 = load %CPU.Word, %CPU.Word* %8
	%10 = load i64, i64* %4
	%11 = getelementptr inbounds [0 x %CPU.Word], [0 x %CPU.Word]* %3, i32 0, i64 %10
	%12 = load %CPU.Word, %CPU.Word* %11
	%13 = icmp ne %CPU.Word %9, %12
	br i1 %13 , label %then_0, label %endif_0
then_0:
	ret i1 0
	br label %endif_0
endif_0:
	%15 = load i64, i64* %4
	%16 = add i64 %15, 1
	store i64 %16, i64* %4
	br label %again_1
break_1:
	%17 = urem i64 %len, 8
	%18 = load i64, i64* %4
	%19 = getelementptr inbounds [0 x %CPU.Word], [0 x %CPU.Word]* %2, i32 0, i64 %18
	%20 = bitcast %CPU.Word* %19 to [0 x i8]*
	%21 = load i64, i64* %4
	%22 = getelementptr inbounds [0 x %CPU.Word], [0 x %CPU.Word]* %3, i32 0, i64 %21
	%23 = bitcast %CPU.Word* %22 to [0 x i8]*
	store i64 0, i64* %4
	br label %again_2
again_2:
	%24 = load i64, i64* %4
	%25 = icmp ult i64 %24, %17
	br i1 %25 , label %body_2, label %break_2
body_2:
	%26 = load i64, i64* %4
	%27 = getelementptr inbounds [0 x i8], [0 x i8]* %20, i32 0, i64 %26
	%28 = load i8, i8* %27
	%29 = load i64, i64* %4
	%30 = getelementptr inbounds [0 x i8], [0 x i8]* %23, i32 0, i64 %29
	%31 = load i8, i8* %30
	%32 = icmp ne i8 %28, %31
	br i1 %32 , label %then_1, label %endif_1
then_1:
	ret i1 0
	br label %endif_1
endif_1:
	%34 = load i64, i64* %4
	%35 = add i64 %34, 1
	store i64 %35, i64* %4
	br label %again_2
break_2:
	ret i1 1
}

; MODULE: fsm

; -- print includes --
; from included assert
declare void @assert(%Bool %cond)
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
; -- print imports 'fsm' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'fsm' --
; -- strings --
@.str1 = private constant [52 x i8] [i8 91, i8 37, i8 115, i8 93, i8 32, i8 102, i8 115, i8 109, i8 32, i8 116, i8 105, i8 109, i8 101, i8 111, i8 117, i8 116, i8 32, i8 40, i8 37, i8 117, i8 41, i8 32, i8 111, i8 99, i8 99, i8 117, i8 114, i8 101, i8 100, i8 44, i8 32, i8 115, i8 119, i8 105, i8 116, i8 99, i8 104, i8 95, i8 116, i8 111, i8 95, i8 115, i8 116, i8 97, i8 103, i8 101, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
@.str2 = private constant [23 x i8] [i8 91, i8 37, i8 115, i8 93, i8 32, i8 35, i8 37, i8 115, i8 95, i8 37, i8 117, i8 32, i8 45, i8 62, i8 32, i8 35, i8 37, i8 115, i8 95, i8 37, i8 117, i8 10, i8 0]
@.str3 = private constant [7 x i8] [i8 60, i8 110, i8 117, i8 108, i8 108, i8 62, i8 0]
; -- endstrings --
%fsm_StageId = type %Word16;
%fsm_ComplexState = type {
	%fsm_StateDesc*,
	%fsm_StageId
};

%fsm_StateServiceRoutine = type %fsm_ComplexState (%fsm_ComplexState, i8*);
%fsm_StateDesc = type {
	%Str8*,
	%Nat16,
	%fsm_StateServiceRoutine*
};

%fsm_FSM = type {
	%Str8*,
	%fsm_ComplexState,
	%fsm_ComplexState,
	i8*,
	%Nat32,
	%Bool
};

define void @fsm_init(%fsm_FSM* %self, %Str8* %id, %fsm_StateDesc* %initState, i8* %payload) {
	br label %.temps
.start:
	%1 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 0
	store %Str8* %id, %Str8** %1
	%2 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 1
	%3 = bitcast %fsm_ComplexState* %2 to i8*
	call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(i8* %3, i8 0, %Nat32 16, i1 0)
	%4 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %2, %Int32 0, %Int32 0
	store %fsm_StateDesc* %initState, %fsm_StateDesc** %4
	%5 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 2
	%6 = bitcast %fsm_ComplexState* %5 to i8*
	call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(i8* %6, i8 0, %Nat32 16, i1 0)
	%7 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %5, %Int32 0, %Int32 0
	store %fsm_StateDesc* %initState, %fsm_StateDesc** %7
	%8 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 3
	store i8* %payload, i8** %8
	%9 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 4
	store %Nat32 0, %Nat32* %9
	%10 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 5
	store %Bool 0, %Bool* %10
	ret void
.temps:
	br label %.start
}

define void @fsm_task(%fsm_FSM* %self) {
	br label %.temps
.start:
; if_0
	%1 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 5
	%2 = load %Bool, %Bool* %1
	br %Bool %2 , label %then_0, label %endif_0
then_0:
	%3 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 5
	store %Bool 0, %Bool* %3
	%4 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 2
	%5 = call %fsm_ComplexState @fsm_cmdNextStage(%fsm_FSM* %self)
	store %fsm_ComplexState %5, %fsm_ComplexState* %4
	%6 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 0
	%7 = load %Str8*, %Str8** %6
	%8 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 2, %Int32 1
	%9 = load %fsm_StageId, %fsm_StageId* %8
	%10 = zext %fsm_StageId %9 to %Int32
	%11 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([52 x i8]* @.str1 to [0 x i8]*), %Str8* %7, %Nat32 0, %Int32 %10)
	br label %endif_0
endif_0:
; if_1
	%12 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 2
	%13 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 1
	%14 = bitcast %fsm_ComplexState* %12 to i8*
	%15 = bitcast %fsm_ComplexState* %13 to i8*
	%16 = call i1 @__eq.rec.0(i8* %14, i8* %15)
	%17 = icmp eq %Bool %16, 0
	br %Bool %17 , label %then_1, label %endif_1
then_1:
	%18 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 1
	%19 = bitcast %fsm_ComplexState* %state to i8*
	%20 = bitcast %fsm_ComplexState* %18 to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %19, i8* %20, %Nat32 16, i1 0)
	%21 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 2
	%22 = bitcast %fsm_ComplexState* %next_state to i8*
	%23 = bitcast %fsm_ComplexState* %21 to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %22, i8* %23, %Nat32 16, i1 0)
	%24 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 0
	%25 = load %Str8*, %Str8** %24
	%26 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %state, %Int32 0, %Int32 0
	%27 = load %fsm_StateDesc*, %fsm_StateDesc** %26
	%28 = getelementptr %fsm_StateDesc, %fsm_StateDesc* %27, %Int32 0, %Int32 0
	%29 = load %Str8*, %Str8** %28
	%30 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %state, %Int32 0, %Int32 1
	%31 = load %fsm_StageId, %fsm_StageId* %30
	%32 = zext %fsm_StageId %31 to %Int32
	%33 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %next_state, %Int32 0, %Int32 0
	%34 = load %fsm_StateDesc*, %fsm_StateDesc** %33
	%35 = getelementptr %fsm_StateDesc, %fsm_StateDesc* %34, %Int32 0, %Int32 0
	%36 = load %Str8*, %Str8** %35
	%37 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %next_state, %Int32 0, %Int32 1
	%38 = load %fsm_StageId, %fsm_StageId* %37
	%39 = zext %fsm_StageId %38 to %Int32
	%40 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([23 x i8]* @.str2 to [0 x i8]*), %Str8* %25, %Str8* %29, %Int32 %32, %Str8* %36, %Int32 %39)
	%41 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 1
	%42 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 2
	%43 = bitcast %fsm_ComplexState* %41 to i8*
	%44 = bitcast %fsm_ComplexState* %42 to i8*
	call void (i8*, i8*, i32, i1) @llvm.memmove.p0.p0.i32(i8* %43, i8* %44, %Nat32 16, i1 0)
	br label %endif_1
endif_1:
	%45 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 1, %Int32 0
	%46 = load %fsm_StateDesc*, %fsm_StateDesc** %45
	%47 = getelementptr %fsm_StateDesc, %fsm_StateDesc* %46, %Int32 0, %Int32 2
	%48 = load %fsm_StateServiceRoutine*, %fsm_StateServiceRoutine** %47
	%49 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 2
	%50 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 1
	%51 = load %fsm_ComplexState, %fsm_ComplexState* %50
	%52 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 3
	%53 = load i8*, i8** %52
	%54 = call %fsm_ComplexState %48(%fsm_ComplexState %51, i8* %53)
	store %fsm_ComplexState %54, %fsm_ComplexState* %49
	ret void
.temps:
	%state = alloca %fsm_ComplexState
	%next_state = alloca %fsm_ComplexState
	br label %.start
}

define void @fsm_tick(%fsm_FSM* %self) {
	br label %.temps
.start:
; if_0
	%1 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 4
	%2 = load %Nat32, %Nat32* %1
	%3 = icmp ugt %Nat32 %2, 0
	br %Bool %3 , label %then_0, label %endif_0
then_0:
	%4 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 4
	%5 = load %Nat32, %Nat32* %4
	%6 = sub %Nat32 %5, 1
	store %Nat32 %6, %Nat32* %4
; if_1
	%7 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 4
	%8 = load %Nat32, %Nat32* %7
	%9 = icmp eq %Nat32 %8, 0
	br %Bool %9 , label %then_1, label %endif_1
then_1:
	%10 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 5
	store %Bool 1, %Bool* %10
	br label %endif_1
endif_1:
	br label %endif_0
endif_0:
	ret void
.temps:
	br label %.start
}

define %fsm_ComplexState @fsm_cmdSwitchState(%fsm_FSM* %self, %fsm_StateDesc* %state) {
	br label %.temps
.start:
	%1 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 4
	store %Nat32 0, %Nat32* %1
	%2 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 5
	store %Bool 0, %Bool* %2
	%3 = insertvalue %fsm_ComplexState zeroinitializer, %fsm_StateDesc* %state, 0
	ret %fsm_ComplexState %3
.temps:
	br label %.start
}

define %fsm_ComplexState @fsm_cmdSwitchStage(%fsm_FSM* %self, %Word16 %stage) {
	br label %.temps
.start:
	%1 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 4
	store %Nat32 0, %Nat32* %1
	%2 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 5
	store %Bool 0, %Bool* %2
	%3 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 1
	%4 = bitcast %fsm_ComplexState* %newState to i8*
	%5 = bitcast %fsm_ComplexState* %3 to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %4, i8* %5, %Nat32 16, i1 0)
	%6 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %newState, %Int32 0, %Int32 1
	%7 = bitcast %Word16 %stage to %fsm_StageId
	store %fsm_StageId %7, %fsm_StageId* %6
	%8 = load %fsm_ComplexState, %fsm_ComplexState* %newState
	ret %fsm_ComplexState %8
.temps:
	%newState = alloca %fsm_ComplexState, align 8
	br label %.start
}

define %fsm_ComplexState @fsm_cmdNextStage(%fsm_FSM* %self) {
	br label %.temps
.start:
	%1 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 4
	store %Nat32 0, %Nat32* %1
	%2 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 5
	store %Bool 0, %Bool* %2
	%3 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 1
	%4 = bitcast %fsm_ComplexState* %state to i8*
	%5 = bitcast %fsm_ComplexState* %3 to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %4, i8* %5, %Nat32 16, i1 0)
	%6 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %state, %Int32 0, %Int32 1
	%7 = load %fsm_StageId, %fsm_StageId* %6
	%8 = bitcast %fsm_StageId %7 to %Nat16
	%9 = add %Nat16 %8, 1
	%10 = bitcast %fsm_ComplexState* %newState to i8*
	%11 = bitcast %fsm_ComplexState* %state to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %10, i8* %11, %Nat32 16, i1 0)
	%12 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %newState, %Int32 0, %Int32 1
	%13 = bitcast %Nat16 %9 to %fsm_StageId
	store %fsm_StageId %13, %fsm_StageId* %12
	%14 = load %fsm_ComplexState, %fsm_ComplexState* %newState
	ret %fsm_ComplexState %14
.temps:
	%state = alloca %fsm_ComplexState
	%newState = alloca %fsm_ComplexState, align 8
	br label %.start
}

define %fsm_ComplexState @fsm_cmdNextStageLimited(%fsm_FSM* %self, %Nat32 %t) {
	br label %.temps
.start:
	%1 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 4
	store %Nat32 %t, %Nat32* %1
	%2 = getelementptr %fsm_FSM, %fsm_FSM* %self, %Int32 0, %Int32 1
	%3 = bitcast %fsm_ComplexState* %state to i8*
	%4 = bitcast %fsm_ComplexState* %2 to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %3, i8* %4, %Nat32 16, i1 0)
	%5 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %state, %Int32 0, %Int32 1
	%6 = load %fsm_StageId, %fsm_StageId* %5
	%7 = bitcast %fsm_StageId %6 to %Nat16
	%8 = add %Nat16 %7, 1
	%9 = bitcast %fsm_ComplexState* %newState to i8*
	%10 = bitcast %fsm_ComplexState* %state to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %9, i8* %10, %Nat32 16, i1 0)
	%11 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %newState, %Int32 0, %Int32 1
	%12 = bitcast %Nat16 %8 to %fsm_StageId
	store %fsm_StageId %12, %fsm_StageId* %11
	%13 = load %fsm_ComplexState, %fsm_ComplexState* %newState
	ret %fsm_ComplexState %13
.temps:
	%state = alloca %fsm_ComplexState
	%newState = alloca %fsm_ComplexState, align 8
	br label %.start
}

define %fsm_ComplexState @fsm_getComplexState(%fsm_FSM* %__fsm) {
	%fsm = alloca %fsm_FSM
	%1 = bitcast %fsm_FSM* %fsm to i8*
	%2 = bitcast %fsm_FSM* %__fsm to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %1, i8* %2, %Nat32 56, i1 0)
	br label %.temps
.start:
	%3 = getelementptr %fsm_FSM, %fsm_FSM* %fsm, %Int32 0, %Int32 1
	%4 = load %fsm_ComplexState, %fsm_ComplexState* %3
	ret %fsm_ComplexState %4
.temps:
	br label %.start
}

define %fsm_StateDesc* @fsm_getState(%fsm_FSM* %__fsm) {
	%fsm = alloca %fsm_FSM
	%1 = bitcast %fsm_FSM* %fsm to i8*
	%2 = bitcast %fsm_FSM* %__fsm to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %1, i8* %2, %Nat32 56, i1 0)
	br label %.temps
.start:
	%3 = getelementptr %fsm_FSM, %fsm_FSM* %fsm, %Int32 0, %Int32 1, %Int32 0
	%4 = load %fsm_StateDesc*, %fsm_StateDesc** %3
	ret %fsm_StateDesc* %4
.temps:
	br label %.start
}

define %fsm_StageId @fsm_getStage(%fsm_FSM* %__fsm) {
	%fsm = alloca %fsm_FSM
	%1 = bitcast %fsm_FSM* %fsm to i8*
	%2 = bitcast %fsm_FSM* %__fsm to i8*
	call void (i8*, i8*, i32, i1) @llvm.memcpy.p0.p0.i32(i8* %1, i8* %2, %Nat32 56, i1 0)
	br label %.temps
.start:
	%3 = getelementptr %fsm_FSM, %fsm_FSM* %fsm, %Int32 0, %Int32 1, %Int32 1
	%4 = load %fsm_StageId, %fsm_StageId* %3
	ret %fsm_StageId %4
.temps:
	br label %.start
}

define %Str8* @fsm_getStateName(%fsm_FSM* %fsm) {
	br label %.temps
.start:
; if_0
	%1 = getelementptr %fsm_FSM, %fsm_FSM* %fsm, %Int32 0, %Int32 1, %Int32 0
	%2 = load %fsm_StateDesc*, %fsm_StateDesc** %1
	%3 = icmp eq %fsm_StateDesc* %2, null
	br %Bool %3 , label %then_0, label %endif_0
then_0:
	ret %Str8* bitcast ([7 x i8]* @.str3 to [0 x i8]*)
	br label %endif_0
endif_0:
	%5 = getelementptr %fsm_FSM, %fsm_FSM* %fsm, %Int32 0, %Int32 1, %Int32 0
	%6 = load %fsm_StateDesc*, %fsm_StateDesc** %5
	%7 = getelementptr %fsm_StateDesc, %fsm_StateDesc* %6, %Int32 0, %Int32 0
	%8 = load %Str8*, %Str8** %7
	ret %Str8* %8
.temps:
	br label %.start
}



define internal i1 @__eq.rec.0(i8* %a, i8* %b) {
entry:
	%0 = bitcast i8* %a to %fsm_ComplexState*
	%1 = bitcast i8* %b to %fsm_ComplexState*
	%2 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %0, i32 0, i32 0
	%3 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %1, i32 0, i32 0
	%4 = load %fsm_StateDesc*, %fsm_StateDesc** %2
	%5 = load %fsm_StateDesc*, %fsm_StateDesc** %3
	%6 = icmp eq %fsm_StateDesc* %4, %5
	br %Bool %6 , label %field_0, label %ne
field_0:
	%7 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %0, i32 0, i32 1
	%8 = getelementptr %fsm_ComplexState, %fsm_ComplexState* %1, i32 0, i32 1
	%9 = load %fsm_StageId, %fsm_StageId* %7
	%10 = load %fsm_StageId, %fsm_StageId* %8
	%11 = icmp eq %fsm_StageId %9, %10
	br %Bool %11 , label %field_1, label %ne
field_1:
	ret i1 1
ne:
	ret i1 0
}
